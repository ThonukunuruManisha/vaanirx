try:
    from backend.security_guard import validate_external_url
except ImportError:
    from security_guard import validate_external_url
"""
Confluence Wiki integration for VaaniRx.

Two-tier approach:
  1. Real Confluence REST API  — used when CONFLUENCE_URL + credentials are set.
  2. Mock Confluence pages     — realistic pharma wiki data, used for demo when
                                 no Confluence instance is configured.

Environment variables (set in .env to enable real Confluence):
  CONFLUENCE_URL       e.g. https://yourcompany.atlassian.net
  CONFLUENCE_EMAIL     e.g. priya@yourcompany.com
  CONFLUENCE_API_TOKEN Personal API token from id.atlassian.com
  CONFLUENCE_SPACE     Space key to search (default: PHARMA)
"""

import os
import requests
from typing import List, Dict, Any

CONFLUENCE_URL   = os.getenv("CONFLUENCE_URL", "").rstrip("/")
CONFLUENCE_EMAIL = os.getenv("CONFLUENCE_EMAIL", "")
CONFLUENCE_TOKEN = os.getenv("CONFLUENCE_API_TOKEN", "")
CONFLUENCE_SPACE = os.getenv("CONFLUENCE_SPACE", "PHARMA")

_session: requests.Session | None = None


def _get_session() -> requests.Session | None:
    import os
    _u = os.getenv("CONFLUENCE_URL", "").strip()
    if _u:
        validate_external_url(_u)
    global _session
    if not (CONFLUENCE_URL and CONFLUENCE_EMAIL and CONFLUENCE_TOKEN):
        return None
    if _session is None:
        s = requests.Session()
        s.auth = (CONFLUENCE_EMAIL, CONFLUENCE_TOKEN)
        s.headers.update({"Accept": "application/json"})
        _session = s
    return _session


def _strip_html(html: str) -> str:
    """Very lightweight HTML tag stripper — avoids a full BeautifulSoup dependency."""
    import re
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _page_to_doc(page: Dict[str, Any]) -> Dict[str, Any]:
    """Convert a Confluence REST page object to VaaniRx knowledge doc format."""
    body = page.get("body", {}).get("storage", {}).get("value", "")
    plain = _strip_html(body)
    return {
        "id":     f"WIKI-{page['id']}",
        "title":  page.get("title", "Untitled"),
        "type":   "Wiki (Confluence)",
        "language": "EN",
        "source": "Wiki",
        "content": plain[:2000],
        "snippet": plain[:300],
        "url":    f"{CONFLUENCE_URL}/wiki{page.get('_links', {}).get('webui', '')}",
        "translations": {},
    }


def search_confluence(query: str, limit: int = 5) -> List[Dict[str, Any]]:
    """
    Search Confluence for pages matching `query`.
    Returns a list of knowledge-doc dicts (same schema as KNOWLEDGE_DOCS).
    Falls back to mock pages when no credentials are configured.
    """
    s = _get_session()
    if s:
        return _search_real(s, query, limit)
    return _search_mock(query, limit)


def _search_real(s: requests.Session, query: str, limit: int) -> List[Dict[str, Any]]:
    """Hit the Confluence REST Search API (CQL)."""
    cql = f'space="{CONFLUENCE_SPACE}" AND text~"{query}" AND type=page ORDER BY lastmodified DESC'
    url = f"{CONFLUENCE_URL}/wiki/rest/api/content/search"
    params = {
        "cql":    cql,
        "limit":  limit,
        "expand": "body.storage",
    }
    try:
        resp = s.get(url, params=params, timeout=5)
        resp.raise_for_status()
        results = resp.json().get("results", [])
        docs = [_page_to_doc(p) for p in results]
        print(f"[Confluence] Real search '{query}' → {len(docs)} pages", flush=True)
        return docs
    except Exception as e:
        print(f"[Confluence] Real search failed: {e} — using mock", flush=True)
        return _search_mock(query, limit)


# ── Mock Confluence pages (pharma-realistic) ─────────────────────────────────

MOCK_PAGES: List[Dict[str, Any]] = [
    {
        "id": "WIKI-100001",
        "title": "Cold-Chain SOP Overview — Confluence",
        "type": "Wiki (Confluence)",
        "language": "EN",
        "source": "Wiki",
        "content": (
            "WIKI COLD-CHAIN OVERVIEW: This Confluence space documents VaaniRx cold-chain procedures "
            "for all 2-8°C biologics including Insulin Glargine Pens. Key references: "
            "SOP-QA-017 §6.2 (excursion handling), SOP-WH-004 §3.1 (cold room entry), "
            "STB-114 (stability study). "
            "Quick reference: excursions ≤10°C for ≤60 min are within budget; above that, mandatory quarantine. "
            "Owner: QA Lead Priya. Last updated: 2026-10. Space: PHARMA."
        ),
        "snippet": "Cold-chain overview wiki: SOP-QA-017, SOP-WH-004, STB-114. Excursions ≤10°C/60 min OK.",
        "url": "https://yourcompany.atlassian.net/wiki/spaces/PHARMA/pages/100001",
        "keywords": ["cold chain", "sop", "excursion", "wiki", "overview", "insulin", "2-8"],
        "translations": {
            "te": "WIKI: కోల్డ్-చైన్ SOP అవలోకనం — SOP-QA-017, SOP-WH-004, STB-114. 10°C/60 నిమిషాల లోపు విచలనాలు అనుమతించబడతాయి.",
            "hi": "WIKI: कोल्ड-चेन SOP अवलोकन — SOP-QA-017, SOP-WH-004, STB-114. 10°C/60 मिनट से कम विचलन अनुमेय।",
            "ta": "WIKI: குளிர்-சங்கிலி SOP கண்ணோட்டம் — SOP-QA-017, STB-114. 10°C/60 நிமிட வரம்பிற்குள் உள்ள விலகல்கள் அனுமதிக்கப்படும்.",
        },
    },
    {
        "id": "WIKI-100002",
        "title": "Deviation Management Handbook — Confluence",
        "type": "Wiki (Confluence)",
        "language": "EN",
        "source": "Wiki",
        "content": (
            "WIKI DEVIATION HANDBOOK: Step-by-step guide for QMS deviation lifecycle. "
            "Step 1: Immediate containment — isolate batch, record time/temp. "
            "Step 2: Deviation ID assignment — use format DEV-YYYY-NNNN via QMS portal. "
            "Step 3: Root cause analysis — complete within 5 business days. "
            "Step 4: CAPA — assign corrective and preventive actions with due dates. "
            "Step 5: QA release review — Lead QA Officer approval required. "
            "Reference: ICH Q10, 21 CFR Part 211, Schedule M GMP. "
            "Owner: QA Department. Space: PHARMA."
        ),
        "snippet": "Deviation lifecycle wiki: containment → ID → RCA → CAPA → QA release. ICH Q10 / 21 CFR 211.",
        "url": "https://yourcompany.atlassian.net/wiki/spaces/PHARMA/pages/100002",
        "keywords": ["deviation", "capa", "qms", "wiki", "rca", "ich", "cfr", "gmp", "lifecycle"],
        "translations": {
            "te": "WIKI: డీవియేషన్ హ్యాండ్‌బుక్ — బ్యాచ్ అలగా చేయడం, DEV-ID కేటాయించడం, RCA, CAPA, QA రిలీజ్. ICH Q10 / GMP.",
            "hi": "WIKI: विचलन प्रबंधन — बैच अलगाव, DEV-ID, मूल कारण विश्लेषण, CAPA, QA रिलीज़। ICH Q10 / GMP।",
            "ta": "WIKI: விலகல் கையேடு — தனிமைப்படுத்தல், DEV-ID, RCA, CAPA, QA வெளியீடு. ICH Q10 / GMP.",
        },
    },
    {
        "id": "WIKI-100003",
        "title": "CAPA Procedure & Templates — Confluence",
        "type": "Wiki (Confluence)",
        "language": "EN",
        "source": "Wiki",
        "content": (
            "WIKI CAPA PROCEDURE: Corrective and Preventive Action templates for pharma GxP compliance. "
            "CAPA-CA template: Root cause → corrective action → verification date → responsible person. "
            "CAPA-PA template: Risk assessment → preventive action → implementation plan → effectiveness check. "
            "All CAPAs must be linked to their source deviation in QMS. "
            "Effectiveness verification required within 30 days of closure. "
            "FDA 483 observation history: CAPA closure rate must exceed 95% on-time. "
            "Template downloads available. Owner: Regulatory Affairs. Space: PHARMA."
        ),
        "snippet": "CAPA wiki: CA/PA templates, verification timelines, 95% on-time closure rate. FDA 483 linked.",
        "url": "https://yourcompany.atlassian.net/wiki/spaces/PHARMA/pages/100003",
        "keywords": ["capa", "corrective", "preventive", "wiki", "template", "fda", "483", "closure", "verification"],
        "translations": {
            "te": "WIKI: CAPA విధానం — దిద్దుబాటు & నివారణ చర్యలు, టెంప్లేట్లు, FDA 483 చరిత్ర.",
            "hi": "WIKI: CAPA प्रक्रिया — सुधारात्मक और निवारक कार्रवाई टेम्पलेट, FDA 483 इतिहास।",
            "ta": "WIKI: CAPA நடைமுறை — திருத்த மற்றும் தடுப்பு நடவடிக்கை வார்ப்புருக்கள், FDA 483.",
        },
    },
    {
        "id": "WIKI-100004",
        "title": "Adverse Event Reporting Guide (PV) — Confluence",
        "type": "Wiki (Confluence)",
        "language": "EN",
        "source": "Wiki",
        "content": (
            "WIKI PV GUIDE: Pharmacovigilance adverse event reporting for field teams. "
            "Serious AE (SAE) must be reported within 15 days (expedited) to CDSCO. "
            "Non-serious AE reporting window: 90 days. "
            "MedDRA coding: use PT (Preferred Term) and SOC (System Organ Class). "
            "Common insulin AEs to watch: hypoglycemia, injection site reactions (redness, induration, rash), "
            "lipodystrophy, allergic reactions. "
            "Report using VaaniRx ambient safety net — say the symptom and product name. "
            "Regulatory timeline: 15-day expedited, 90-day periodic. Owner: Medical Affairs. Space: PHARMA."
        ),
        "snippet": "PV wiki: SAE 15-day expedited reporting, MedDRA coding, insulin AEs: hypoglycemia, rash, injection site.",
        "url": "https://yourcompany.atlassian.net/wiki/spaces/PHARMA/pages/100004",
        "keywords": ["adverse", "pv", "pharmacovigilance", "wiki", "ae", "sae", "hypoglycemia", "rash",
                     "meddra", "cdsco", "15 day", "injection site", "reaction", "reporting"],
        "translations": {
            "te": "WIKI: PV గైడ్ — ప్రతికూల సంఘటన నివేదన, SAE 15 రోజులు, MedDRA కోడింగ్, ఇన్సులిన్ AEs.",
            "hi": "WIKI: PV गाइड — प्रतिकूल घटना रिपोर्टिंग, SAE 15 दिन, MedDRA कोडिंग, इंसुलिन AE।",
            "ta": "WIKI: PV வழிகாட்டி — SAE 15 நாள் அறிக்கை, MedDRA குறியிடல், இன்சுலின் AE.",
        },
    },
    {
        "id": "WIKI-100005",
        "title": "Batch Release Checklist — Confluence",
        "type": "Wiki (Confluence)",
        "language": "EN",
        "source": "Wiki",
        "content": (
            "WIKI BATCH RELEASE CHECKLIST: QA sign-off requirements before batch dispatch. "
            "1. Certificate of Analysis (CoA) reviewed and within spec. "
            "2. Temperature log review — no unresolved excursions. "
            "3. Deviation status — all open deviations must be CLOSED or formally accepted. "
            "4. ALCOA+ audit trail complete — all entries attributable, legible, contemporaneous. "
            "5. QA Lead e-signature with reason (21 CFR Part 11 compliant). "
            "6. WMS dispatch clearance issued. "
            "Checklist owner: QA Lead Priya. Last reviewed: 2026-09. Space: PHARMA."
        ),
        "snippet": "Batch release wiki checklist: CoA, temp log, deviations closed, ALCOA+, QA e-signature.",
        "url": "https://yourcompany.atlassian.net/wiki/spaces/PHARMA/pages/100005",
        "keywords": ["batch", "release", "checklist", "wiki", "coa", "dispatch", "alcoa", "qa", "signature",
                     "b-2291", "wms"],
        "translations": {
            "te": "WIKI: బ్యాచ్ రిలీజ్ చెక్‌లిస్ట్ — CoA, టెంప్ లాగ్, డీవియేషన్లు మూసివేత, ALCOA+, QA సంతకం.",
            "hi": "WIKI: बैच रिलीज़ चेकलिस्ट — CoA, टेम्प लॉग, डिविएशन बंद, ALCOA+, QA हस्ताक्षर।",
            "ta": "WIKI: தொகுதி வெளியீடு சரிபார்ப்பு — CoA, வெப்பநிலை பதிவு, ALCOA+, QA கையொப்பம்.",
        },
    },
    {
        "id": "WIKI-100006",
        "title": "GMP Training & Onboarding Wiki — Confluence",
        "type": "Wiki (Confluence)",
        "language": "EN",
        "source": "Wiki",
        "content": (
            "WIKI GMP TRAINING: New joiner onboarding for GxP roles. "
            "Module 1: Schedule M GMP fundamentals. "
            "Module 2: Cold-chain handling and temperature monitoring. "
            "Module 3: Deviation and CAPA workflow. "
            "Module 4: Adverse event awareness and pharmacovigilance basics. "
            "Module 5: VaaniRx voice agent usage — commands, PIN protocol, escalation. "
            "Assessment: 80% score required to sign off on any batch operation. "
            "Owner: HR & Compliance. Space: PHARMA."
        ),
        "snippet": "GMP training wiki: Schedule M, cold-chain, deviation, PV, VaaniRx usage. 80% assessment pass.",
        "url": "https://yourcompany.atlassian.net/wiki/spaces/PHARMA/pages/100006",
        "keywords": ["training", "gmp", "wiki", "onboarding", "schedule m", "module", "new joiner",
                     "vaanirx", "assessment", "compliance"],
        "translations": {
            "te": "WIKI: GMP శిక్షణ — షెడ్యూల్ M, కోల్డ్-చైన్, డీవియేషన్, PV, VaaniRx వినియోగం. 80% అసెస్‌మెంట్.",
            "hi": "WIKI: GMP प्रशिक्षण — शेड्यूल M, कोल्ड-चेन, डिविएशन, PV, VaaniRx उपयोग। 80% असेसमेंट।",
            "ta": "WIKI: GMP பயிற்சி — அட்டவணை M, குளிர்-சங்கிலி, விலகல், PV, VaaniRx பயன்பாடு.",
        },
    },
]


def _search_mock(query: str, limit: int) -> List[Dict[str, Any]]:
    """Score and return mock Confluence pages by keyword relevance."""
    q = query.lower()
    scored = []
    for page in MOCK_PAGES:
        score = 0
        for kw in page.get("keywords", []):
            if kw in q:
                score += 4
        for token in q.split():
            if len(token) > 2 and token in page["content"].lower():
                score += 2
            if len(token) > 2 and token in page["title"].lower():
                score += 3
        if score > 0:
            scored.append((score, page))

    scored.sort(key=lambda x: x[0], reverse=True)
    results = [p for _, p in scored[:limit]]

    # Always return at least 1 result for general wiki queries
    if not results and any(w in q for w in ["wiki", "confluence", "handbook", "guide", "procedure"]):
        results = MOCK_PAGES[:2]

    print(f"[Confluence] Mock search '{query}' → {len(results)} pages", flush=True)
    return results
