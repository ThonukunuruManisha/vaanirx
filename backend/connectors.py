"""
Enterprise connector mocks for VaaniRx — SharePoint and Google Drive.

Both connectors are fully in-memory mocks (no external API calls).  They
expose realistic pharmaceutical warehouse documents covering SOPs, training
records, audit reports, label specifications (SharePoint) and shift handovers,
cold-chain incidents, and medical rep call notes (Google Drive).

Public API
----------
search_sharepoint(query, top_k, user_role)   -> list[dict]
search_drive(query, top_k, user_role)        -> list[dict]
search_all_connectors(query, top_k, user_role) -> list[dict]  (merged, deduped)
get_connector_status()                        -> dict
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

# ---------------------------------------------------------------------------
# Shared roles used in permission lists
# ---------------------------------------------------------------------------
ALL_ROLES = ["qa_lead", "field_operator", "safety_officer", "warehouse_manager", "medical_rep"]

# ---------------------------------------------------------------------------
# SharePoint mock documents
# ---------------------------------------------------------------------------

_SHAREPOINT_DOCS: list[dict[str, Any]] = [
    {
        "id": "SP-001",
        "title": "SOP-QA-017: Cold-Chain Excursion Handling Procedure",
        "type": "Standard Operating Procedure",
        "source": "SharePoint",
        "language": "EN",
        "snippet": (
            "This SOP defines the step-by-step response protocol when a temperature excursion "
            "is detected in cold rooms CR-04 through CR-08 or during transit for 2–8°C biologics "
            "including Insulin Glargine Pens (batch B-2291). "
            "Excursions ≤10°C lasting ≤60 minutes are within the validated thermal excursion budget "
            "and require documentation only. "
            "Excursions exceeding these limits mandate immediate batch quarantine, QA notification "
            "within 15 minutes, and a Deviation Record (DEV-YYYY-NNNN) in the QMS portal."
        ),
        "permissions": ["qa_lead", "field_operator", "safety_officer", "warehouse_manager"],
        "keywords": [
            "cold chain", "excursion", "sop", "qa-017", "temperature", "insulin", "glargine",
            "batch", "b-2291", "cr-04", "quarantine", "deviation", "2-8", "biologic",
        ],
        "translations": {
            "te": (
                "SOP-QA-017: కోల్డ్-చైన్ తాపమాన విచలన నిర్వహణ విధానం. "
                "CR-04 లేదా రవాణాలో 2–8°C జీవ ఔషధాలకు తాపమాన విచలనం ≤10°C, ≤60 నిమిషాలు అయితే "
                "కేవలం డాక్యుమెంటేషన్ అవసరం. "
                "ఆ పరిమితులు మించిన విచలనాలకు బ్యాచ్ క్వారంటైన్ మరియు QA నోటిఫికేషన్ తప్పనిసరి."
            ),
            "hi": (
                "SOP-QA-017: कोल्ड-चेन तापमान विचलन प्रबंधन प्रक्रिया। "
                "CR-04 या परिवहन में 2–8°C जैविक दवाओं के लिए ≤10°C, ≤60 मिनट का विचलन "
                "केवल दस्तावेज़ीकरण योग्य है। "
                "इससे अधिक विचलन पर तत्काल बैच क्वारंटाइन और QA सूचना अनिवार्य है।"
            ),
        },
    },
    {
        "id": "SP-002",
        "title": "SOP-WH-004: Cold Room Entry and Monitoring Protocol",
        "type": "Standard Operating Procedure",
        "source": "SharePoint",
        "language": "EN",
        "snippet": (
            "SOP-WH-004 governs the entry procedures, PPE requirements, and continuous temperature "
            "monitoring obligations for cold rooms CR-01 through CR-08 at the Hyderabad distribution "
            "warehouse. "
            "Operators must verify the digital door seal is intact and log entry time in the WMS "
            "terminal before accessing any cold room. "
            "Continuous data logger readings must remain within 2.0°C–8.0°C; alarm threshold set at "
            "8.5°C triggers an automated alert to the warehouse manager and QA lead within 2 minutes."
        ),
        "permissions": ["qa_lead", "field_operator", "safety_officer", "warehouse_manager"],
        "keywords": [
            "cold room", "cr-04", "cr-01", "cr-08", "entry", "ppe", "monitoring", "wh-004",
            "sop", "data logger", "alarm", "seal", "wms", "temperature", "warehouse",
        ],
        "translations": {
            "te": (
                "SOP-WH-004: కోల్డ్ రూమ్ ప్రవేశ విధానం. ఆపరేటర్లు WMS లో ప్రవేశ సమయం నమోదు చేయాలి. "
                "2.0°C–8.0°C పరిధిలో ఉండాలి; 8.5°C మించిన అలారం warehouse manager మరియు QA కి 2 నిమిషాల్లో పంపబడుతుంది."
            ),
            "hi": (
                "SOP-WH-004: कोल्ड रूम प्रवेश प्रोटोकॉल। ऑपरेटर WMS में प्रवेश समय दर्ज करें। "
                "2.0–8.0°C सीमा में रहना अनिवार्य; 8.5°C पर अलार्म 2 मिनट में QA को सूचित करता है।"
            ),
        },
    },
    {
        "id": "SP-003",
        "title": "TRN-GMP-2026: Annual GMP Training Records — Warehouse Staff",
        "type": "Training Record",
        "source": "SharePoint",
        "language": "EN",
        "snippet": (
            "This document contains the 2026 annual GMP training completion records for all warehouse "
            "and distribution staff at the Hyderabad facility, indexed by employee ID and role. "
            "Training modules covered: Schedule M GMP fundamentals, cold-chain SOP refresher, "
            "deviation and CAPA workflow, pharmacovigilance awareness, and VaaniRx voice-agent usage. "
            "Minimum passing score: 80%. Records are retained for a period of 5 years per Schedule M "
            "requirements and are subject to regulatory inspection."
        ),
        "permissions": ["qa_lead", "warehouse_manager"],
        "keywords": [
            "training", "gmp", "records", "trn", "2026", "schedule m", "annual", "employee",
            "completion", "warehouse", "capa", "pharmacovigilance", "80%", "inspection",
        ],
        "translations": {
            "te": (
                "TRN-GMP-2026: 2026 వార్షిక GMP శిక్షణ నమోదులు — హైదరాబాద్ సౌకర్యం. "
                "షెడ్యూల్ M, కోల్డ్-చైన్, CAPA, PV మాడ్యూల్స్. కనీస ఉత్తీర్ణత 80%. 5 సంవత్సరాలు నిల్వ."
            ),
            "hi": (
                "TRN-GMP-2026: 2026 वार्षिक GMP प्रशिक्षण रिकॉर्ड — हैदराबाद सुविधा। "
                "शेड्यूल M, कोल्ड-चेन, CAPA, PV मॉड्यूल। न्यूनतम 80% अंक। 5 साल संग्रहण।"
            ),
        },
    },
    {
        "id": "SP-004",
        "title": "AUD-QA-2026-Q3: Internal Audit Report — Cold Storage Compliance",
        "type": "Audit Report",
        "source": "SharePoint",
        "language": "EN",
        "snippet": (
            "Q3 2026 internal audit of cold storage units CR-01 through CR-08 at the Hyderabad "
            "facility conducted by the QA Lead and an external GMP consultant. "
            "Findings: CR-04 door gasket showing early wear (Observation OB-14); data logger "
            "calibration certificate for CR-06 expired on 2026-08-31 (Critical finding CF-02). "
            "Batch B-2291 (Insulin Glargine 100 IU/mL pens) temperature logs reviewed — two minor "
            "excursions recorded within validated budget; no batch impact. "
            "CAPA due: CF-02 corrective action must be closed by 2026-10-15."
        ),
        "permissions": ["qa_lead", "safety_officer"],
        "keywords": [
            "audit", "q3", "2026", "cold storage", "cr-04", "cr-06", "cr-08", "compliance",
            "finding", "capa", "insulin", "glargine", "b-2291", "gasket", "calibration",
            "excursion", "observation", "critical",
        ],
        "translations": {
            "te": (
                "AUD-QA-2026-Q3: Q3 2026 అంతర్గత ఆడిట్ నివేదిక. CR-04 డోర్ గాస్కెట్ అరిగిపోతోంది (OB-14); "
                "CR-06 క్యాలిబ్రేషన్ గడువు ముగిసింది (CF-02). బ్యాచ్ B-2291 తాపమాన లాగ్స్ సమీక్షించబడ్డాయి."
            ),
            "hi": (
                "AUD-QA-2026-Q3: Q3 2026 आंतरिक ऑडिट रिपोर्ट। CR-04 डोर गैस्केट घिसाव (OB-14); "
                "CR-06 कैलिब्रेशन समाप्त (CF-02)। बैच B-2291 तापमान लॉग समीक्षित।"
            ),
        },
    },
    {
        "id": "SP-005",
        "title": "LBL-INS-2026: Label Specification — Insulin Glargine 100 IU/mL Pen",
        "type": "Label Specification",
        "source": "SharePoint",
        "language": "EN",
        "snippet": (
            "Approved label specification for Insulin Glargine 100 IU/mL SoloStar pen (SKU: INS-GLA-100-SS) "
            "as per CDSCO Schedule D and Drugs & Cosmetics Act Rule 96. "
            "Label must display: batch number, manufacturing date, expiry date (24-month shelf life), "
            "storage condition '2°C–8°C — Do not freeze', Braille embossing on outer carton, and "
            "bilingual text (English + regional language of distribution state). "
            "Version 3.1 approved by Regulatory Affairs on 2026-06-01; supersedes version 3.0."
        ),
        "permissions": ["qa_lead", "safety_officer", "warehouse_manager"],
        "keywords": [
            "label", "specification", "insulin", "glargine", "100 iu", "pen", "solostar",
            "cdsco", "schedule d", "braille", "bilingual", "expiry", "batch", "b-2291",
            "storage", "2-8", "regulatory", "carton",
        ],
        "translations": {
            "te": (
                "LBL-INS-2026: ఇన్సులిన్ గ్లార్జైన్ 100 IU/mL పెన్ లేబుల్ స్పెసిఫికేషన్. "
                "CDSCO షెడ్యూల్ D ప్రకారం: బ్యాచ్ నంబర్, గడువు తేదీ, '2–8°C — స్తంభింపజేయవద్దు', "
                "బ్రెయిలీ మరియు ద్విభాషా వచనం. వెర్షన్ 3.1."
            ),
            "hi": (
                "LBL-INS-2026: इंसुलिन ग्लार्जिन 100 IU/mL पेन लेबल विनिर्देश। "
                "CDSCO शेड्यूल D: बैच नं., समाप्ति तिथि, '2–8°C — जमाएं नहीं', ब्रेल और द्विभाषी पाठ। संस्करण 3.1।"
            ),
        },
    },
    {
        "id": "SP-006",
        "title": "SOP-QA-031: Batch Release Authorization Procedure",
        "type": "Standard Operating Procedure",
        "source": "SharePoint",
        "language": "EN",
        "snippet": (
            "SOP-QA-031 defines the authority matrix and documentation sequence for releasing a "
            "pharmaceutical batch from quarantine to approved-for-dispatch status. "
            "Prerequisites: Certificate of Analysis within spec, all temperature logs reviewed with "
            "no unresolved excursions, all open deviations formally closed or risk-accepted by QA Lead, "
            "and ALCOA+ audit trail verified. "
            "QA Lead e-signature (21 CFR Part 11 compliant) in the QMS portal triggers automatic "
            "WMS dispatch clearance for batch B-2291 and similar biologics."
        ),
        "permissions": ["qa_lead"],
        "keywords": [
            "batch release", "authorization", "qa-031", "sop", "quarantine", "dispatch",
            "coa", "alcoa", "deviation", "21 cfr", "wms", "b-2291", "e-signature", "biologics",
        ],
        "translations": {
            "te": (
                "SOP-QA-031: బ్యాచ్ రిలీజ్ అధికారం విధానం. QA Lead e-సంతకం తర్వాత WMS డిస్పాచ్ క్లియరెన్స్. "
                "CoA, తాపమాన లాగ్, డీవియేషన్ క్లోజ్డ్, ALCOA+ అవసరం."
            ),
            "hi": (
                "SOP-QA-031: बैच रिलीज़ प्राधिकरण प्रक्रिया। QA Lead e-हस्ताक्षर के बाद WMS डिस्पैच क्लियरेंस। "
                "CoA, तापमान लॉग, डिविएशन बंद, ALCOA+ आवश्यक।"
            ),
        },
    },
    {
        "id": "SP-007",
        "title": "STB-114: Insulin Glargine Thermal Stability Study Summary",
        "type": "Stability Report",
        "source": "SharePoint",
        "language": "EN",
        "snippet": (
            "STB-114 summarises the validated thermal stability profile for Insulin Glargine "
            "100 IU/mL pens under ICH Q1A(R2) conditions. "
            "Accelerated stability (25°C/60% RH, 6 months): potency retained ≥98%; no aggregation. "
            "Validated excursion budget: cumulative exposure up to 15°C for a maximum of 72 hours "
            "over the full shelf life does not impact product quality. "
            "In-use stability: once a pen is in use, it may be stored at room temperature (≤25°C) "
            "for up to 28 days without refrigeration."
        ),
        "permissions": ["qa_lead", "safety_officer", "medical_rep"],
        "keywords": [
            "stability", "stb-114", "insulin", "glargine", "thermal", "ich q1a", "excursion budget",
            "72 hours", "15°c", "potency", "in-use", "28 days", "room temperature", "shelf life",
        ],
        "translations": {
            "te": (
                "STB-114: ఇన్సులిన్ గ్లార్జైన్ థర్మల్ స్థిరత్వ అధ్యయనం. "
                "సంచిత బహిర్గతత 15°C, 72 గంటల వరకు నాణ్యతను ప్రభావితం చేయదు. "
                "పెన్ వాడుకలో ఉంటే ≤25°C లో 28 రోజులు నిల్వ చేయవచ్చు."
            ),
            "hi": (
                "STB-114: इंसुलिन ग्लार्जिन थर्मल स्थिरता अध्ययन। "
                "15°C तक 72 घंटे तक संचित एक्सपोज़र उत्पाद गुणवत्ता को प्रभावित नहीं करता। "
                "उपयोग में पेन ≤25°C पर 28 दिन तक संग्रहीत किया जा सकता है।"
            ),
        },
    },
]

# ---------------------------------------------------------------------------
# Google Drive mock documents
# ---------------------------------------------------------------------------

_DRIVE_DOCS: list[dict[str, Any]] = [
    {
        "id": "GD-001",
        "title": "Shift Handover Report — Cold Room CR-04 — 2026-11-28 Night Shift",
        "type": "Shift Handover Report",
        "source": "Google Drive",
        "language": "EN",
        "snippet": (
            "Night shift (22:00–06:00) handover for cold room CR-04 completed by operator Ravi Kumar "
            "(EMP-0472) and acknowledged by incoming operator Meena Reddy (EMP-0511). "
            "CR-04 maintained within 2.3°C–7.8°C throughout the shift; one brief door-open event "
            "at 02:14 (3 minutes) logged but within excursion budget per SOP-QA-017. "
            "Batch B-2291 (Insulin Glargine pens, 2,400 units) stored in bays A3–A6; "
            "no anomalies noted. Next calibration due: data logger DL-CR04-02 on 2026-12-05."
        ),
        "permissions": ["qa_lead", "field_operator", "warehouse_manager"],
        "keywords": [
            "shift handover", "cr-04", "night shift", "2026-11-28", "ravi kumar", "operator",
            "insulin", "glargine", "b-2291", "door", "excursion", "data logger", "calibration",
            "cold room", "temperature",
        ],
        "translations": {
            "te": (
                "షిఫ్ట్ హ్యాండోవర్ — CR-04 — 2026-11-28 రాత్రి షిఫ్ట్. రవి కుమార్ → మీనా రెడ్డి. "
                "CR-04 మొత్తం 2.3–7.8°C. 02:14 కి 3 నిమిషాలు తలుపు తెరవడం బడ్జెట్ లోపలే. "
                "బ్యాచ్ B-2291 బేస్ A3–A6 లో నిల్వ చేయబడింది."
            ),
            "hi": (
                "शिफ्ट हैंडओवर — CR-04 — 2026-11-28 रात्रि शिफ्ट। रवि कुमार → मीना रेड्डी। "
                "CR-04 पूरे शिफ्ट में 2.3–7.8°C। 02:14 पर 3 मिनट दरवाज़ा खुला — बजट सीमा में। "
                "बैच B-2291 बे A3–A6 में संग्रहित।"
            ),
        },
    },
    {
        "id": "GD-002",
        "title": "Cold-Chain Incident Log — CCI-2026-047 — CR-04 Alarm Event",
        "type": "Cold-Chain Incident Log",
        "source": "Google Drive",
        "language": "EN",
        "snippet": (
            "Incident CCI-2026-047 recorded on 2026-11-25 at 03:42 IST: temperature alarm triggered "
            "in cold room CR-04 when sensor reading reached 8.7°C following a compressor fault. "
            "Responding operator (EMP-0472) confirmed sensor reading and initiated SOP-QA-017 "
            "excursion protocol within 8 minutes of alarm. "
            "Batch B-2291 quarantined at 03:50; QA Lead Priya Sharma notified at 03:52. "
            "Compressor fault rectified by maintenance at 05:15; CR-04 restored to 4.1°C by 05:40. "
            "Deviation record DEV-2026-0183 raised; stability assessment pending per STB-114."
        ),
        "permissions": ["qa_lead", "field_operator", "safety_officer", "warehouse_manager"],
        "keywords": [
            "incident", "cci-2026-047", "cr-04", "alarm", "compressor", "8.7°c", "excursion",
            "quarantine", "b-2291", "deviation", "dev-2026-0183", "stability", "stb-114",
            "2026-11-25", "priya", "cold chain", "fault",
        ],
        "translations": {
            "te": (
                "సంఘటన CCI-2026-047: 2026-11-25, 03:42 IST — CR-04 లో 8.7°C అలారం. "
                "బ్యాచ్ B-2291 క్వారంటైన్, DEV-2026-0183 లేవనెత్తబడింది. "
                "కంప్రెసర్ 05:15 కి సరిచేయబడింది; CR-04 05:40 కి 4.1°C కి పునరుద్ధరించబడింది."
            ),
            "hi": (
                "घटना CCI-2026-047: 2026-11-25, 03:42 IST — CR-04 में 8.7°C अलार्म। "
                "बैच B-2291 क्वारंटाइन, DEV-2026-0183 दर्ज। "
                "कंप्रेसर 05:15 पर ठीक; CR-04 05:40 पर 4.1°C पर बहाल।"
            ),
        },
    },
    {
        "id": "GD-003",
        "title": "Medical Rep Call Note — Dr. Anjali Mehta — Insulin Glargine Detail",
        "type": "Medical Rep Call Note",
        "source": "Google Drive",
        "language": "EN",
        "snippet": (
            "Call conducted by medical rep Suresh Babu (REP-0219) with Dr. Anjali Mehta (endocrinologist, "
            "KIMS Hospital, Hyderabad) on 2026-11-20. "
            "Dr. Mehta expressed interest in switching her type-2 diabetes panel from NPH insulin to "
            "Insulin Glargine 100 IU/mL SoloStar pens, citing patient adherence and reduced nocturnal "
            "hypoglycemia data from ORIGIN trial. "
            "Key objection: hospital formulary approval pending; rep to follow up with formulary committee "
            "in December. Next call scheduled 2026-12-10. Sample request: 10 pens for physician trial."
        ),
        "permissions": ["medical_rep", "qa_lead"],
        "keywords": [
            "medical rep", "call note", "dr anjali mehta", "insulin glargine", "solostar",
            "hypoglycemia", "type 2 diabetes", "nph", "origin trial", "formulary", "kims",
            "hyderabad", "suresh babu", "sample",
        ],
        "translations": {
            "te": (
                "మెడికల్ రెప్ కాల్ నోట్ — డా. అంజలి మెహతా. ఇన్సులిన్ గ్లార్జైన్ SoloStar పెన్లు. "
                "NPH నుండి మారాలనే ఆసక్తి; రాత్రిపూట హైపోగ్లైసీమియా తగ్గించే ప్రయోజనం. "
                "ఫార్ములరీ అప్రూవల్ పెండింగ్; తదుపరి కాల్ 2026-12-10."
            ),
            "hi": (
                "मेडिकल रेप कॉल नोट — डॉ. अंजली मेहता। इंसुलिन ग्लार्जिन SoloStar पेन। "
                "NPH से बदलने की रुचि; रात्रिकालीन हाइपोग्लाइसीमिया में कमी। "
                "फॉर्मुलरी अनुमोदन लंबित; अगली कॉल 2026-12-10।"
            ),
        },
    },
    {
        "id": "GD-004",
        "title": "Shift Handover Report — Dispatch Bay DB-02 — 2026-11-29 Morning Shift",
        "type": "Shift Handover Report",
        "source": "Google Drive",
        "language": "EN",
        "snippet": (
            "Morning shift (06:00–14:00) handover for dispatch bay DB-02 completed by supervisor "
            "Lakshmi Naidu (EMP-0388). "
            "Batch B-2291 dispatch clearance received from QA at 07:45; 1,800 units (Insulin Glargine "
            "pens) loaded onto refrigerated van RV-07 with active GPS temperature monitoring. "
            "Van pre-cooled to 4°C before loading; loading completed in 22 minutes (within 30-minute "
            "open-air limit per SOP-WH-004 §4.3). "
            "Remaining 600 units returned to CR-04 bay A5; handover signed by incoming supervisor."
        ),
        "permissions": ["qa_lead", "field_operator", "warehouse_manager"],
        "keywords": [
            "shift handover", "dispatch", "db-02", "2026-11-29", "b-2291", "insulin", "glargine",
            "refrigerated van", "rv-07", "gps", "loading", "sop-wh-004", "cr-04", "morning shift",
            "pre-cooled",
        ],
        "translations": {
            "te": (
                "షిఫ్ట్ హ్యాండోవర్ — డిస్పాచ్ బే DB-02 — 2026-11-29 ఉదయ షిఫ్ట్. "
                "బ్యాచ్ B-2291 — 1,800 యూనిట్లు RV-07 వ్యాన్ లో లోడ్ చేయబడ్డాయి. "
                "వ్యాన్ 4°C కి ముందే చల్లబరచబడింది; లోడింగ్ 22 నిమిషాల్లో పూర్తి."
            ),
            "hi": (
                "शिफ्ट हैंडओवर — डिस्पैच बे DB-02 — 2026-11-29 सुबह शिफ्ट। "
                "बैच B-2291 — 1,800 यूनिट RV-07 वैन में लोड। "
                "वैन 4°C पर प्री-कूल्ड; लोडिंग 22 मिनट में पूर्ण।"
            ),
        },
    },
    {
        "id": "GD-005",
        "title": "Cold-Chain Incident Log — CCI-2026-039 — Transit Excursion RV-03",
        "type": "Cold-Chain Incident Log",
        "source": "Google Drive",
        "language": "EN",
        "snippet": (
            "Incident CCI-2026-039 recorded on 2026-10-14: refrigerated van RV-03 experienced a "
            "refrigeration unit failure en route to Vijayawada depot. "
            "GPS temperature log shows cargo compartment reached 11.2°C for approximately 85 minutes "
            "before driver initiated emergency call and parked at a cold-storage depot in Nalgonda. "
            "Cargo: 950 units Insulin Glargine 100 IU/mL pens (batch B-2278). "
            "Incident exceeds validated excursion budget (>10°C/>60 min); batch B-2278 placed under "
            "quarantine. Stability assessment per STB-114 initiated; CAPA DEV-2026-0151 open."
        ),
        "permissions": ["qa_lead", "safety_officer", "warehouse_manager"],
        "keywords": [
            "incident", "cci-2026-039", "transit", "rv-03", "refrigeration failure", "11.2°c",
            "85 minutes", "excursion", "vijayawada", "nalgonda", "b-2278", "insulin", "glargine",
            "quarantine", "stb-114", "capa", "dev-2026-0151",
        ],
        "translations": {
            "te": (
                "సంఘటన CCI-2026-039: RV-03 వ్యాన్ రిఫ్రిజరేషన్ వైఫల్యం. "
                "కార్గో 85 నిమిషాలు 11.2°C కి చేరింది — బడ్జెట్ మించింది. "
                "బ్యాచ్ B-2278 క్వారంటైన్; స్థిరత్వ అంచనా STB-114 ప్రకారం ప్రారంభించబడింది."
            ),
            "hi": (
                "घटना CCI-2026-039: RV-03 वैन रेफ्रिजरेशन विफलता। "
                "कार्गो 85 मिनट 11.2°C तक — बजट से अधिक। "
                "बैच B-2278 क्वारंटाइन; STB-114 के अनुसार स्थिरता मूल्यांकन शुरू।"
            ),
        },
    },
]

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _score_doc(doc: dict[str, Any], query: str) -> int:
    """Return a relevance score for a document against a free-text query."""
    q = query.lower()
    score = 0
    for kw in doc.get("keywords", []):
        if kw in q:
            score += 4
    content_haystack = (doc["title"] + " " + doc["snippet"]).lower()
    for token in q.split():
        if len(token) < 3:
            continue
        if token in doc["title"].lower():
            score += 3
        elif token in doc["snippet"].lower():
            score += 2
        elif token in " ".join(doc.get("keywords", [])):
            score += 1
    return score


def _filter_by_role(docs: list[dict[str, Any]], user_role: str) -> list[dict[str, Any]]:
    """Return only documents that include user_role in their permissions list."""
    return [d for d in docs if user_role in d.get("permissions", [])]


def _rank_and_slice(
    docs: list[dict[str, Any]],
    query: str,
    top_k: int,
) -> list[dict[str, Any]]:
    """Score, sort, and return top_k documents. Falls back to first top_k if no scores."""
    scored = [(doc, _score_doc(doc, query)) for doc in docs]
    scored.sort(key=lambda x: x[1], reverse=True)
    # Keep only positively scored results when any exist; otherwise return top_k as fallback
    positive = [(d, s) for d, s in scored if s > 0]
    source = positive if positive else scored
    return [d for d, _ in source[:top_k]]


def _safe_copy(doc: dict[str, Any]) -> dict[str, Any]:
    """Return a shallow copy without internal fields (keywords)."""
    return {k: v for k, v in doc.items() if k != "keywords"}


# ---------------------------------------------------------------------------
# Public search functions
# ---------------------------------------------------------------------------

def search_sharepoint(
    query: str,
    top_k: int = 3,
    user_role: str = "field_operator",
) -> list[dict[str, Any]]:
    """
    Keyword-search the mock SharePoint document library.

    Parameters
    ----------
    query     : Free-text search string.
    top_k     : Maximum number of results to return.
    user_role : Caller's role; documents whose permissions list does not include
                this role are filtered out before ranking.

    Returns
    -------
    List of document dicts (id, title, type, source, language, snippet,
    permissions, translations).  Never raises; returns [] on no match.
    """
    permitted = _filter_by_role(_SHAREPOINT_DOCS, user_role)
    ranked = _rank_and_slice(permitted, query, top_k)
    results = [_safe_copy(d) for d in ranked]
    print(
        f"[SharePoint] search '{query}' role={user_role} → {len(results)} docs",
        flush=True,
    )
    return results


def search_drive(
    query: str,
    top_k: int = 3,
    user_role: str = "field_operator",
) -> list[dict[str, Any]]:
    """
    Keyword-search the mock Google Drive document store.

    Parameters
    ----------
    query     : Free-text search string.
    top_k     : Maximum number of results to return.
    user_role : Caller's role; documents whose permissions list does not include
                this role are filtered out before ranking.

    Returns
    -------
    List of document dicts (id, title, type, source, language, snippet,
    permissions, translations).  Never raises; returns [] on no match.
    """
    permitted = _filter_by_role(_DRIVE_DOCS, user_role)
    ranked = _rank_and_slice(permitted, query, top_k)
    results = [_safe_copy(d) for d in ranked]
    print(
        f"[Google Drive] search '{query}' role={user_role} → {len(results)} docs",
        flush=True,
    )
    return results


def search_all_connectors(
    query: str,
    top_k: int = 3,
    user_role: str = "field_operator",
) -> list[dict[str, Any]]:
    """
    Search both SharePoint and Google Drive, merge results, deduplicate by id,
    and return the top_k highest-scoring documents across both sources.

    Parameters
    ----------
    query     : Free-text search string.
    top_k     : Maximum total results to return.
    user_role : Role used for permission filtering in both connectors.

    Returns
    -------
    Deduplicated, ranked list of document dicts from either source.
    """
    # Gather a wider candidate pool from each source before merging
    sp_pool = _filter_by_role(_SHAREPOINT_DOCS, user_role)
    gd_pool = _filter_by_role(_DRIVE_DOCS, user_role)

    combined: list[dict[str, Any]] = sp_pool + gd_pool

    # Deduplicate by id (preserves first occurrence)
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for doc in combined:
        if doc["id"] not in seen:
            seen.add(doc["id"])
            unique.append(doc)

    ranked = _rank_and_slice(unique, query, top_k)
    results = [_safe_copy(d) for d in ranked]
    print(
        f"[Connectors] merged search '{query}' role={user_role} → {len(results)} docs "
        f"(SP:{len(sp_pool)} GD:{len(gd_pool)})",
        flush=True,
    )
    return results


# ---------------------------------------------------------------------------
# Connector status
# ---------------------------------------------------------------------------

_INDEXED_AT = "2026-12-01T06:00:00Z"


def get_connector_status() -> dict[str, Any]:
    """
    Return operational status for each configured connector.

    Returns a dict with keys 'sharepoint' and 'google_drive', each containing:
      name        : Human-readable connector name.
      doc_count   : Number of mock documents in the index.
      indexed_at  : ISO-8601 timestamp of the last (simulated) index run.
      connected   : bool — always True for mock connectors.
      mode        : 'mock' (no live API credentials required).
    """
    return {
        "sharepoint": {
            "name": "SharePoint (Pharma SOP Library)",
            "doc_count": len(_SHAREPOINT_DOCS),
            "indexed_at": _INDEXED_AT,
            "connected": True,
            "mode": "mock",
        },
        "google_drive": {
            "name": "Google Drive (Field Operations)",
            "doc_count": len(_DRIVE_DOCS),
            "indexed_at": _INDEXED_AT,
            "connected": True,
            "mode": "mock",
        },
    }
