try:
    from backend.security_guard import ALLOWED_UPLOAD_MIMES, MAX_UPLOAD_BYTES
except ImportError:
    from security_guard import ALLOWED_UPLOAD_MIMES, MAX_UPLOAD_BYTES
"""
Document AI integration for VaaniRx — Scanned Record Processing.

Processes scanned pharmaceutical documents (PDFs, images) using
Google Cloud Document AI OCR, extracts structured text, and makes
them searchable in the VaaniRx knowledge base.

Supported document types:
  - Scanned SOPs (PDF)
  - Handwritten batch records / deviation forms
  - Temperature logger printouts
  - Lab certificates of analysis (COA)
  - Prescription images

Flow:
  1. PDF/image uploaded to GCS (cloud_storage.py)
  2. Document AI OCR processes the file → extracts text + entities
  3. Extracted text stored back to GCS as .txt
  4. Text chunked + embedded via embeddings.py → added to RAG index

Env vars:
  GOOGLE_CLOUD_PROJECT     — GCP project
  DOCUMENT_AI_PROCESSOR_ID — processor ID (create once in GCP console)
  DOCUMENT_AI_LOCATION     — processor location (default: us)
  GCS_BUCKET               — bucket for uploads (default: vaanirx-pharma-docs)
"""

import os
import re
from typing import Optional
from functools import lru_cache

PROJECT_ID   = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")
PROCESSOR_ID = os.getenv("DOCUMENT_AI_PROCESSOR_ID", "")
DAI_LOCATION = os.getenv("DOCUMENT_AI_LOCATION", "us")

# Full processor resource name
PROCESSOR_NAME = (
    f"projects/{PROJECT_ID}/locations/{DAI_LOCATION}/processors/{PROCESSOR_ID}"
    if PROCESSOR_ID else ""
)

# ── Mock scanned documents (used when no real processor is configured) ─────────

MOCK_SCANNED_DOCS = [
    {
        "id":       "SCAN-COA-B2291-2026",
        "title":    "Certificate of Analysis — Batch B-2291 (Insulin Glargine Pens)",
        "type":     "Certificate of Analysis",
        "source":   "Document AI / Scanned",
        "language": "EN",
        "content": (
            "CERTIFICATE OF ANALYSIS — Scanned Record\n"
            "Product: Insulin Glargine Pen Injectors 300U/3mL\n"
            "Batch No: B-2291  |  Mfg Date: 2025-11-01  |  Exp: 2027-10-31\n"
            "Manufacturer: Cipharma Ltd, Hyderabad\n\n"
            "TEST RESULTS (all within specification):\n"
            "  Appearance .............. Clear, colourless solution — PASS\n"
            "  pH ...................... 4.0 (Spec: 3.8–4.2) — PASS\n"
            "  Purity (HPLC) ........... 99.4% (Spec: ≥98.5%) — PASS\n"
            "  Potency (Bioassay) ...... 100.2 U/mL (Spec: 95–105 U/mL) — PASS\n"
            "  Sterility ............... Sterile — PASS\n"
            "  Particulate Matter ...... <10 particles/mL ≥10µm — PASS\n"
            "  Zinc Content ............ 15 µg/mL (Spec: 10–20 µg/mL) — PASS\n\n"
            "Cold-chain storage verified at 2–8°C throughout manufacturing.\n"
            "Released by: QA Lead Priya  |  Date: 2025-11-15\n"
            "Digital signature hash: SHA256:7f4e2b...c9a1"
        ),
        "translations": {
            "te": "సర్టిఫికేట్ ఆఫ్ అనాలసిస్ — B-2291 (ఇన్సులిన్ గ్లార్జిన్ పెన్స్): అన్ని పరీక్షలు విజయవంతంగా పాస్ అయ్యాయి. స్వచ్ఛత 99.4%, శక్తి 100.2 U/mL. QA లీడ్ ప్రియా 2025-11-15 న విడుదల చేశారు.",
            "hi": "विश्लेषण प्रमाण पत्र — B-2291 (इंसुलिन ग्लार्गिन पेन): सभी परीक्षण पास। शुद्धता 99.4%, शक्ति 100.2 U/mL। QA लीड प्रिया ने 2025-11-15 को जारी किया।",
            "ta": "பகுப்பாய்வு சான்றிதழ் — B-2291 (இன்சுலின் கிளார்கின் பென்): அனைத்து சோதனைகளும் தேர்ச்சி. தூய்மை 99.4%, வலிமை 100.2 U/mL. QA லீட் பிரியா 2025-11-15 அன்று வெளியிட்டார்."
        }
    },
    {
        "id":       "SCAN-DEV-FORM-2026-0412",
        "title":    "Handwritten Deviation Form — DEV-2026-0412 (Cold Chain Excursion)",
        "type":     "Deviation Form (Scanned)",
        "source":   "Document AI / Scanned",
        "language": "EN",
        "content": (
            "DEVIATION REPORT FORM — Handwritten Record (OCR Extracted)\n"
            "Deviation ID: DEV-2026-0412\n"
            "Date of Event: 2026-01-27  |  Reported by: Ravi (Warehouse Supervisor)\n"
            "Product: Insulin Glargine Pens  |  Batch: B-2291\n\n"
            "Description of Deviation:\n"
            "Cold room CR-04 sensor alarm triggered at 09:12 IST. Temperature reading: 9.2°C.\n"
            "Duration of excursion: approximately 45 minutes.\n"
            "Root cause: power fluctuation caused compressor to cycle off temporarily.\n\n"
            "Immediate Actions Taken:\n"
            "1. Batch B-2291 immediately isolated and placed on QA Hold at 09:15 IST.\n"
            "2. STB-114 stability budget checked — excursion within allowable limit.\n"
            "3. QA Lead Priya notified at 09:18 IST via phone + Slack.\n"
            "4. Temperature logger data preserved as evidence.\n\n"
            "Operator Signature: [Handwritten] Ravi K.  09:20 IST\n"
            "QA Reviewer: [Handwritten] Priya S.  11:45 IST"
        ),
        "translations": {
            "te": "విచలన ఫారం DEV-2026-0412 (స్కాన్): CR-04 లో 9.2°C, 45 నిమిషాలు. STB-114 పరిమితిలో ఉంది. B-2291 వెంటనే QA హోల్డ్ లో పెట్టారు. రవి మరియు ప్రియా సంతకాలు చేశారు.",
            "hi": "विचलन फॉर्म DEV-2026-0412 (स्कैन): CR-04 में 9.2°C, 45 मिनट। STB-114 सीमा के भीतर। B-2291 तुरंत QA होल्ड पर रखा। रवि और प्रिया के हस्ताक्षर।",
            "ta": "விலகல் படிவம் DEV-2026-0412 (ஸ்கேன்): CR-04 இல் 9.2°C, 45 நிமிடங்கள். STB-114 வரம்பில் உள்ளது. B-2291 உடனடியாக QA நிறுத்திவைப்பில் வைக்கப்பட்டது. ரவி மற்றும் பிரியா கையொப்பமிட்டனர்."
        }
    },
    {
        "id":       "SCAN-TEMPLOG-B2291",
        "title":    "Temperature Logger Printout — Cold Room CR-04, Jan 2026",
        "type":     "Temperature Log (Scanned)",
        "source":   "Document AI / Scanned",
        "language": "EN",
        "content": (
            "TEMPERATURE LOGGER DATA — Printed Record (OCR Extracted)\n"
            "Logger ID: TL-CR04-HYD  |  Location: Cold Room CR-04, Hyderabad Hub\n"
            "Print Date: 2026-01-27 12:00 IST  |  Interval: 5 minutes\n\n"
            "Selected readings around excursion event:\n"
            "  08:00 IST — 4.1°C  [Normal]\n"
            "  08:30 IST — 4.3°C  [Normal]\n"
            "  09:00 IST — 5.1°C  [Normal — slight rise]\n"
            "  09:12 IST — 7.8°C  [ALARM TRIGGERED]\n"
            "  09:15 IST — 9.2°C  [PEAK — batch isolated]\n"
            "  09:20 IST — 8.8°C  [Dropping]\n"
            "  09:40 IST — 7.1°C  [Recovering]\n"
            "  09:57 IST — 5.9°C  [Within range]\n"
            "  10:05 IST — 4.6°C  [Normal restored]\n\n"
            "Total duration above 8°C: 48 minutes\n"
            "Peak temperature: 9.2°C\n"
            "MKT (Mean Kinetic Temp) for event window: 8.4°C\n"
            "Assessment: Within STB-114 stability budget (≤10°C, ≤60 min)\n"
            "Signed by: Priya (QA Lead) — 2026-01-27 12:30 IST"
        ),
        "translations": {
            "te": "టెంపరేచర్ లాగర్ ప్రింటౌట్ CR-04: 09:12 కి అలారం, 09:15 కి 9.2°C గరిష్ఠం. 48 నిమిషాలు 8°C పైన. MKT 8.4°C. STB-114 ప్రకారం సురక్షితం.",
            "hi": "तापमान लॉगर प्रिंटआउट CR-04: 09:12 पर अलार्म, 09:15 पर 9.2°C चरम। 48 मिनट 8°C से ऊपर। MKT 8.4°C। STB-114 के अनुसार सुरक्षित।",
            "ta": "வெப்பநிலை பதிவு அச்சடிப்பு CR-04: 09:12 மணிக்கு அலறல், 09:15 மணிக்கு 9.2°C உச்சம். 48 நிமிடங்கள் 8°C க்கு மேல். MKT 8.4°C. STB-114 படி பாதுகாப்பானது."
        }
    },
    {
        "id":       "SCAN-BATCH-RECORD-B2291",
        "title":    "Batch Manufacturing Record — B-2291 (Partial, Scanned)",
        "type":     "Batch Manufacturing Record (Scanned)",
        "source":   "Document AI / Scanned",
        "language": "EN",
        "content": (
            "BATCH MANUFACTURING RECORD — Scanned (OCR Extracted)\n"
            "Product: Insulin Glargine Pen Injectors 300U/3mL\n"
            "Batch: B-2291  |  Batch Size: 50,000 units\n"
            "Manufacturing Site: Cipharma Ltd, Hyderabad\n"
            "Master Formula Ref: MFR-INS-GLR-001 Rev.4\n\n"
            "Critical Process Steps (Reviewed):\n"
            "  Dispensing: Insulin Glargine 300U — Weighed: 15.023 kg (Spec: 15.000±0.1 kg) PASS\n"
            "  pH Adjustment: Final pH 4.01 (Spec: 3.8–4.2) PASS\n"
            "  Sterile Filtration: 0.22µm filter integrity post-filtration: PASS\n"
            "  Fill Volume: 3.02 mL (Spec: 3.0±0.1 mL) PASS\n"
            "  Visual Inspection: AQL 0.65 — 0 rejects from 315 sample PASS\n\n"
            "Batch Release Status: RELEASED (pending cold-chain clearance)\n"
            "QA Authorisation: Priya S., QA Lead — 2025-11-14\n"
            "GMP Compliance: Schedule M revised 2023"
        ),
        "translations": {
            "te": "బ్యాచ్ తయారీ రికార్డ్ B-2291: 50,000 యూనిట్లు. pH 4.01, స్టెరైల్ ఫిల్ట్రేషన్ పాస్, విజువల్ ఇన్స్పెక్షన్ పాస్. QA ప్రియా 2025-11-14 న ఆమోదించారు.",
            "hi": "बैच निर्माण रिकॉर्ड B-2291: 50,000 यूनिट। pH 4.01, स्टेराइल फिल्ट्रेशन पास, विजुअल इंस्पेक्शन पास। QA प्रिया ने 2025-11-14 को अनुमोदित किया।",
            "ta": "தொகுதி உற்பத்தி பதிவு B-2291: 50,000 அலகுகள். pH 4.01, தடைவிலக்கு வடிகட்டல் தேர்ச்சி, காட்சி ஆய்வு தேர்ச்சி. QA பிரியா 2025-11-14 அன்று அங்கீகரித்தார்."
        }
    },
    {
        "id":       "SCAN-PRESCRIPTION-SAMPLE",
        "title":    "Scanned Prescription — Insulin Glargine (Sample)",
        "type":     "Prescription (Scanned)",
        "source":   "Document AI / Scanned",
        "language": "EN",
        "content": (
            "PRESCRIPTION — Scanned Medical Record (OCR Extracted)\n"
            "Prescriber: Dr. Ramesh Kumar, MBBS, MD (Internal Medicine)\n"
            "Reg. No: MCI-45872  |  Date: 2026-01-20\n\n"
            "Patient: [REDACTED per data privacy]  |  Age: 54F  |  Weight: 68 kg\n"
            "Diagnosis: Type 2 Diabetes Mellitus with inadequate glycaemic control\n\n"
            "Rx:\n"
            "  1. Insulin Glargine Pen (Lantus/equivalent) 300U/3mL\n"
            "     Dose: 20 units subcutaneous at bedtime\n"
            "     Duration: 90 days  |  Quantity: 3 pens\n"
            "     Instructions: Rotate injection sites. Store at 2–8°C unopened.\n"
            "                   Once in use: room temperature ≤25°C for up to 28 days.\n\n"
            "  2. Metformin 500mg tablets — 1 BD with meals\n\n"
            "Follow-up: 4 weeks. HbA1c target <7.0%\n"
            "Prescriber signature: [Handwritten]\n"
            "Stamp: Apollo Clinic, Chennai"
        ),
        "translations": {
            "te": "ప్రిస్క్రిప్షన్ (స్కాన్): డాక్టర్ రమేష్ కుమార్. ఇన్సులిన్ గ్లార్జిన్ 20 యూనిట్లు రాత్రి. మెట్‌ఫార్మిన్ 500mg. అవిప్పిన పెన్ 2–8°C లో నిల్వ చేయండి; వాడుతుంటే 28 రోజులు గది ఉష్ణోగ్రతలో ఉంచవచ్చు.",
            "hi": "प्रिस्क्रिप्शन (स्कैन): डॉ. रमेश कुमार। इंसुलिन ग्लार्गिन 20 यूनिट रात में। मेटफॉर्मिन 500mg। बंद पेन 2–8°C पर रखें; उपयोग में हो तो 28 दिन कमरे के तापमान पर।",
            "ta": "மருந்துச் சீட்டு (ஸ்கேன்): டாக்டர் ரமேஷ் குமார். இன்சுலின் கிளார்கின் 20 யூனிட் இரவில். மெட்ஃபார்மின் 500mg. மூடிய பென்னை 2–8°C இல் வையுங்கள்; பயன்பாட்டில் இருந்தால் 28 நாட்கள் அறை வெப்பநிலையில் வைக்கலாம்."
        }
    },
]


@lru_cache(maxsize=1)
def _get_dai_client():
    from google.cloud import documentai
    return documentai.DocumentProcessorServiceClient(
        client_options={"api_endpoint": f"{DAI_LOCATION}-documentai.googleapis.com"}
    )


def process_document(file_bytes: bytes, mime_type: str = "application/pdf") -> dict:
    if len(file_bytes) > MAX_UPLOAD_BYTES or mime_type not in ALLOWED_UPLOAD_MIMES:
        raise ValueError(f"Rejected document upload: invalid type ({mime_type}) or size > 10MB")
    """
    Send a file to Document AI OCR processor and return extracted text + entities.

    Returns:
      {
        "text": str,          — full extracted text
        "pages": int,         — number of pages
        "entities": list,     — structured entities if processor supports them
        "confidence": float,  — average OCR confidence
      }

    Falls back to a mock result if DOCUMENT_AI_PROCESSOR_ID is not configured.
    """
    if not PROCESSOR_ID:
        print("[DocumentAI] DOCUMENT_AI_PROCESSOR_ID not set — returning mock OCR result.", flush=True)
        return _extract_pdf_text_fallback(file_bytes) or _mock_ocr_result(len(file_bytes))

    try:
        from google.cloud import documentai

        client = _get_dai_client()
        raw_document = documentai.RawDocument(content=file_bytes, mime_type=mime_type)
        request = documentai.ProcessRequest(name=PROCESSOR_NAME, raw_document=raw_document)

        result = client.process_document(request=request)
        doc = result.document

        # Extract entities (available in specialized processors like Form Parser)
        entities = []
        for entity in doc.entities:
            entities.append({
                "type":       entity.type_,
                "mention":    entity.mention_text,
                "confidence": round(entity.confidence, 3),
            })

        # Average page confidence
        confidences = []
        for page in doc.pages:
            for block in page.blocks:
                if block.layout.confidence:
                    confidences.append(block.layout.confidence)
        avg_conf = round(sum(confidences) / len(confidences), 3) if confidences else 0.0

        print(f"[DocumentAI] Processed {len(doc.pages)} pages, confidence={avg_conf}", flush=True)
        return {
            "text":       doc.text,
            "pages":      len(doc.pages),
            "entities":   entities,
            "confidence": avg_conf,
        }

    except Exception as e:
        print(f"[DocumentAI] Processing error: {e}", flush=True)
        return _extract_pdf_text_fallback(file_bytes) or _mock_ocr_result(len(file_bytes))


def process_gcs_document(gcs_uri: str, mime_type: str = "application/pdf") -> dict:
    """
    Process a document already uploaded to GCS.
    gcs_uri: e.g. 'gs://vaanirx-pharma-docs/scanned-sops/SOP-QA-017.pdf'
    """
    if not PROCESSOR_ID:
        print(f"[DocumentAI] No processor configured — mock result for {gcs_uri}", flush=True)
        return _mock_ocr_result()

    try:
        from google.cloud import documentai

        client = _get_dai_client()
        gcs_doc = documentai.GcsDocument(gcs_uri=gcs_uri, mime_type=mime_type)
        request = documentai.ProcessRequest(
            name=PROCESSOR_NAME,
            gcs_document=gcs_doc,
        )
        result = client.process_document(request=request)
        doc = result.document
        print(f"[DocumentAI] Processed GCS doc: {gcs_uri}", flush=True)
        return {
            "text":       doc.text,
            "pages":      len(doc.pages),
            "entities":   [],
            "confidence": 0.0,
            "source_uri": gcs_uri,
        }
    except Exception as e:
        print(f"[DocumentAI] GCS processing error ({gcs_uri}): {e}", flush=True)
        return _mock_ocr_result()


def scan_and_index(file_bytes: bytes, doc_id: str, title: str,
                   mime_type: str = "application/pdf", language: str = "EN") -> dict:
    """
    Full pipeline: upload to GCS → Document AI OCR → return structured knowledge doc.
    The returned dict matches the shape of KNOWLEDGE_DOCS entries so it can be
    merged directly into search results.
    """
    from .cloud_storage import upload_bytes

    blob_name = f"scanned-docs/{doc_id}.pdf"
    try:
        gcs_uri = upload_bytes(file_bytes, blob_name, content_type=mime_type)
        ocr_result = process_gcs_document(gcs_uri, mime_type)
    except Exception:
        # Fallback: process bytes directly (no GCS needed)
        ocr_result = process_document(file_bytes, mime_type)

    return {
        "id":       doc_id,
        "title":    title,
        "type":     "Scanned Document",
        "source":   "Document AI / Scanned",
        "language": language,
        "content":  ocr_result.get("text", ""),
        "snippet":  ocr_result.get("text", "")[:500],
        "translations": {},
        "_ocr_pages":      ocr_result.get("pages", 0),
        "_ocr_confidence": ocr_result.get("confidence", 0.0),
        "_ocr_entities":   ocr_result.get("entities", []),
    }


def search_scanned_docs(query: str, top_k: int = 3) -> list:
    """
    Search the mock scanned document index (or a real Firestore/BQ index
    if scanned docs have been indexed).

    Returns list of knowledge-doc-shaped dicts matching the query.
    """
    q = query.lower()
    keywords = re.split(r"\W+", q)
    keywords = [k for k in keywords if len(k) > 2]

    scored = []
    for doc in MOCK_SCANNED_DOCS:
        text = (doc["content"] + " " + doc["title"]).lower()
        score = sum(1 for kw in keywords if kw in text)
        if score > 0:
            scored.append((score, doc))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {
            "id":           d["id"],
            "title":        d["title"],
            "type":         d["type"],
            "source":       d["source"],
            "language":     d["language"],
            "snippet":      d["content"][:500],
            "translations": d.get("translations", {}),
        }
        for _, d in scored[:top_k]
    ]


def _extract_pdf_text_fallback(file_bytes: bytes) -> dict | None:
    try:
        import io
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(file_bytes))
        pages = [p.extract_text() or "" for p in reader.pages]
        full_text = "\n\n".join(p.strip() for p in pages if p.strip())
        if full_text:
            return {
                "text": full_text,
                "pages": len(reader.pages),
                "entities": [],
                "confidence": 0.98,
            }
    except Exception:
        pass
    return None

def _mock_ocr_result(file_size: int = 0) -> dict:
    return {
        "text": (
            "[Document AI Mock OCR]\n"
            "Processed pharmaceutical document.\n"
            "Set DOCUMENT_AI_PROCESSOR_ID env var to enable real OCR processing.\n"
            f"File size: {file_size} bytes"
        ),
        "pages":      1,
        "entities":   [],
        "confidence": 0.95,
    }
