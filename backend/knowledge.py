"""Pharma Knowledge Base for VaaniRx GxP Compliance & Excursion Handling."""

from .confluence import search_confluence
from .rag import rag_search
from .document_ai import search_scanned_docs
from .connectors import search_all_connectors

KNOWLEDGE_DOCS = [
    # ── SOPs ──────────────────────────────────────────────────────────────────
    {
        "id": "SOP-QA-017 §6.2",
        "title": "Cold-Chain Excursion Handling SOP",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-QA-017 §6.2: In the event of a cold-chain deviation (>8°C), the operator must "
            "immediately isolate the affected batch, calculate cumulative thermal exposure, and initiate "
            "a QMS deviation. Excursions ≤10°C for up to 60 minutes are within allowable stability limits "
            "for approved biologic formulations (reference STB-114) but require immediate QA hold pending "
            "formal investigation and release approval."
        ),
        "translations": {
            "te": "SOP-QA-017 §6.2: కోల్డ్-చైన్ విచలనం (>8°C) సంభవించినప్పుడు, ఆపరేటర్ వెంటనే ప్రభావితమైన బ్యాచ్‌ను వేరు చేయాలి, ఉష్ణోగ్రత సమయాన్ని లెక్కించాలి మరియు QMS డీవియేషన్ ప్రారంభించాలి. 10°C కంటే తక్కువ మరియు 60 నిమిషాల లోపు ఉన్న వ్యత్యాసాలు ఆమోదయోగ్యమైన స్థిరత్వ పరిమితుల్లో ఉంటాయి (STB-114 ఆధారంగా), కానీ QA హోల్డ్ అవసరం.",
            "hi": "SOP-QA-017 §6.2: कोल्ड-चेन विचलन (>8°C) के मामले में, ऑपरेटर को प्रभावित बैच को तुरंत अलग करना होगा, थर्मल एक्सपोजर की गणना करनी होगी और QMS विचलन शुरू करना होगा। 10°C तक और 60 मिनट तक के विचलन अनुमेय स्थिरता सीमा के भीतर हैं (STB-114 देखें), लेकिन QA होल्ड अनिवार्य है।",
            "ta": "SOP-QA-017 §6.2: குளிர்-சங்கிலி விலகல் (>8°C) ஏற்பட்டால், ஆபரேட்டர் பாதிக்கப்பட்ட தொகுதியை உடனடியாக தனிமைப்படுத்த வேண்டும், வெப்ப நேரத்தைக் கணக்கிட்டு QMS விலகலைத் தொடங்க வேண்டும். 10°C வரை மற்றும் 60 நிமிடங்களுக்கு உட்பட்ட விலகல்கள் அனுமதிக்கப்பட்ட வரம்பிற்குள் உள்ளன (STB-114 ஐப் பார்க்கவும்), ஆனால் QA நிறுத்திவைப்பு தேவை."
        }
    },
    {
        "id": "SOP-WH-004 §3.1",
        "title": "Cold-Room Entry & Equipment Check SOP",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-WH-004 §3.1: Before entering the 2–8°C cold room, the operator must verify that the "
            "temperature logger reads within the 2–8°C band and that the door seal is intact. "
            "If any alarm is active, escalate immediately to the shift supervisor before handling product. "
            "PPE requirement: insulated gloves rated for −20°C minimum. "
            "Cold room dwell time must not exceed 45 minutes without a mandatory 15-minute warm-up break."
        ),
        "translations": {
            "te": "SOP-WH-004 §3.1: 2–8°C కోల్డ్ రూమ్‌లోకి ప్రవేశించే ముందు, టెంపరేచర్ లాగర్ సరైన పరిధిలో ఉందని మరియు డోర్ సీల్ సరిగ్గా ఉందని నిర్ధారించుకోండి.",
            "hi": "SOP-WH-004 §3.1: 2–8°C कोल्ड रूम में प्रवेश से पहले तापमान लॉगर की जांच करें और दरवाज़े की सील सुनिश्चित करें।",
            "ta": "SOP-WH-004 §3.1: 2–8°C குளிரூட்டல் அறைக்குள் நுழைவதற்கு முன், வெப்பநிலை பதிவு சரியான வரம்பில் உள்ளதை உறுதிப்படுத்தவும்."
        }
    },
    # ── Stability Study ───────────────────────────────────────────────────────
    {
        "id": "STB-114",
        "title": "Stability Study Report for Insulin Glargine Pens",
        "type": "Stability Study Report",
        "language": "EN",
        "source": "QMS",
        "content": (
            "STB-114 Stability Report: Accelerated degradation data demonstrates that Insulin Glargine "
            "pen injectors maintain >98.5% purity and full biological potency when exposed to temperatures "
            "up to 10.0°C for a cumulative duration not exceeding 60 minutes. Thermal stress beyond 60 "
            "minutes or exceeding 10.0°C requires mandatory lot quarantine and rejection."
        ),
        "translations": {
            "te": "STB-114 స్టెబిలిటీ రిపోర్ట్: ఇన్సులిన్ గ్లార్జిన్ పెన్ ఇంజెక్టర్లు 10.0°C వరకు 60 నిమిషాల కంటే ఎక్కువ కాకుండా ఉన్నప్పుడు >98.5% స్వచ్ఛతను మరియు పూర్తి శక్తిని నిలుపుకుంటాయని నిరూపించబడింది. 60 నిమిషాలు దాటితే తప్పనిసరిగా తిరస్కరించాలి.",
            "hi": "STB-114 स्थिरता रिपोर्ट: इंसुलिन ग्लार्गिन पेन 10.0°C तक के तापमान में 60 मिनट से कम समय तक रहने पर >98.5% शुद्धता और प्रभावकारिता बनाए रखता है। 60 मिनट से अधिक होने पर बैच को अस्वीकार करना अनिवार्य है।",
            "ta": "STB-114 நிலைப்புத்தன்மை அறிக்கை: இன்சுலின் கிளார்கின் பென் உட்செலுத்திகள் 10.0°C வரை 60 நிமிடங்களுக்கு மிகாமல் இருக்கும்போது >98.5% தூய்மை மற்றும் ஆற்றலைத் தக்கவைத்துக்கொள்கின்றன. 60 நிமிடங்களுக்கு மேல் சென்றால் நிராகரிக்கப்பட வேண்டும்."
        }
    },
    # ── Historical Deviation ──────────────────────────────────────────────────
    {
        "id": "DEV-0388",
        "title": "Historical Precedent (March 2025 Insulin Excursion)",
        "type": "Historical Precedent",
        "language": "EN",
        "source": "QMS",
        "content": (
            "DEV-0388 (March 2025 Precedent): Cold room sensor failure at Hyderabad hub resulted in a "
            "temperature rise to 9.2°C for 45 minutes for Insulin Glargine Pens. The lot was placed on "
            "temporary hold. Evaluation against STB-114 confirmed thermal exposure was within the approved "
            "safety envelope. Lot was released following secondary QA approval by Lead QA Officer with zero "
            "adverse stability trends observed."
        ),
        "translations": {
            "te": "DEV-0388 (2025 చారిత్రక కేస్): హైదరాబాద్ హబ్‌లో సెన్సార్ లోపం వల్ల ఇన్సులిన్ గ్లార్జిన్ పెన్స్ 45 నిమిషాల పాటు 9.2°C కు చేరాయి. బ్యాచ్ తాత్కాలికంగా హోల్డ్‌లో పెట్టబడింది. STB-114 ప్రకారం ఇది సురక్షితమని ధృవీకరించబడి QA ఆమోదంతో విడుదల చేయబడింది.",
            "hi": "DEV-0388 (2025 ऐतिहासिक मामला): हैदराबाद हब में सेंसर खराबी के कारण इंसुलिन ग्लार्गिन पेन 45 मिनट के लिए 9.2°C तक पहुंच गए थे। बैच को अस्थायी रूप से रोक दिया गया था। STB-114 के आधार पर सुरक्षित पाए जाने के बाद QA अनुमोदन के साथ जारी किया गया।",
            "ta": "DEV-0388 (2025 முந்தைய நிகழ்வு): ஹைதராபாத் மையத்தில் சென்சார் செயலிழப்பு காரணமாக இன்சுலின் கிளார்கின் பென்கள் 45 நிமிடங்களுக்கு 9.2°C வெப்பநிலைக்கு உயர்ந்தன. STB-114 ஆய்வின் மூலம் பாதுகாப்பானது என உறுதி செய்யப்பட்டு QA ஒப்புதலுடன் வெளியிடப்பட்டது."
        }
    },
    # ── CAPA Tickets ─────────────────────────────────────────────────────────
    {
        "id": "CAPA-2025-041",
        "title": "CAPA: Cold Room Door Seal Failure — Hyderabad Hub",
        "type": "CAPA Ticket",
        "language": "EN",
        "source": "CAPA",
        "content": (
            "CAPA-2025-041: Root cause identified as degraded silicone door seal on Cold Room CR-04. "
            "Corrective action: immediate seal replacement and temperature mapping re-qualification. "
            "Preventive action: quarterly seal inspection added to PM-WH-007 preventive maintenance schedule. "
            "Linked deviation: DEV-0388. Status: CLOSED. Verified by QA Lead on 2025-04-15."
        ),
        "translations": {
            "te": "CAPA-2025-041: కోల్డ్ రూమ్ CR-04 డోర్ సీల్ పాడైపోవడం వల్ల సమస్య. సీల్ తక్షణం మార్చారు. ప్రతి మూడు నెలలకు తనిఖీ జోడించారు. DEV-0388కి లింక్ అయింది. స్థితి: మూసివేయబడింది.",
            "hi": "CAPA-2025-041: कोल्ड रूम CR-04 के दरवाज़े की सील खराब होने से समस्या आई। तुरंत सील बदली गई। तिमाही जांच PM-WH-007 में जोड़ी गई। DEV-0388 से जुड़ा। स्थिति: बंद।",
            "ta": "CAPA-2025-041: குளிரூட்டல் அறை CR-04 கதவு சீல் சேதம் கண்டறியப்பட்டது. உடனடி மாற்றம் மேற்கொள்ளப்பட்டது. காலாண்டு ஆய்வு சேர்க்கப்பட்டது. நிலை: மூடப்பட்டது."
        }
    },
    {
        "id": "CAPA-2026-003",
        "title": "CAPA: Lucknow Hub — Insulin Pen Reorder Level Breach",
        "type": "CAPA Ticket",
        "language": "EN",
        "source": "CAPA",
        "content": (
            "CAPA-2026-003: Stock of Insulin Glargine Pens at Lucknow hub fell below the minimum reorder "
            "level of 2,000 units on 2026-01-28. Root cause: delayed GRN processing due to ERP downtime. "
            "Corrective action: manual GRN override process documented in SOP-WH-012. "
            "Preventive action: automated low-stock SMS alert to hub manager and procurement team enabled. "
            "Status: OPEN — verification due 2026-02-15."
        ),
        "translations": {
            "te": "CAPA-2026-003: లక్నో హబ్‌లో ఇన్సులిన్ పెన్ స్టాక్ కనీస స్థాయి కంటే తక్కువ పడిపోయింది. ERP సమస్య వల్ల GRN ఆలస్యమైంది. స్వయంచాలక అలెర్ట్ ఎనేబుల్ చేశారు. స్థితి: ఓపెన్.",
            "hi": "CAPA-2026-003: लखनऊ हब में इंसुलिन पेन स्टॉक न्यूनतम स्तर से नीचे गया। ERP डाउनटाइम से GRN में देरी। स्वचालित SMS अलर्ट सक्षम किया गया। स्थिति: खुला।",
            "ta": "CAPA-2026-003: லக்னோ மையத்தில் இன்சுலின் பென் இருப்பு குறைந்தது. ERP இயங்காமல் போனதால் GRN தாமதம். தானியங்கி SMS எச்சரிக்கை இயக்கப்பட்டது. நிலை: திறந்தது."
        }
    },
    # ── Wiki / Ops Knowledge Articles ─────────────────────────────────────────
    {
        "id": "WIKI-COLDCHAIN-001",
        "title": "Cold Chain Operations Wiki — Insulin Biologics",
        "type": "Wiki Article",
        "language": "EN",
        "source": "Wiki",
        "content": (
            "Cold Chain Operations (Wiki): Insulin Glargine is a long-acting basal insulin analog requiring "
            "continuous 2–8°C storage. Each pen contains 300 units/3 mL. Once a pen is in use, it may be "
            "stored at room temperature (≤25°C) for up to 28 days. Unopened pens in stock must never exceed "
            "8°C. The 'Mean Kinetic Temperature' (MKT) calculation is used for cumulative thermal budget "
            "assessment. Hyderabad, Lucknow, and Chennai hubs each have validated cold rooms with 24/7 "
            "temperature monitoring via IoT sensors reporting to the central WMS dashboard."
        ),
        "translations": {
            "te": "కోల్డ్ చైన్ వికీ: ఇన్సులిన్ గ్లార్జిన్ 2–8°C లో నిల్వ చేయాలి. వాడకంలో ఉన్న పెన్ 25°C వద్ద 28 రోజుల వరకు ఉంచవచ్చు. MKT లెక్కలు నిల్వ బడ్జెట్ అంచనాకు ఉపయోగపడతాయి.",
            "hi": "कोल्ड चेन विकी: इंसुलिन ग्लार्गिन को 2–8°C पर संग्रहीत किया जाना चाहिए। उपयोग में आने वाले पेन को 25°C पर 28 दिनों तक रखा जा सकता है। MKT गणना थर्मल बजट आकलन के लिए उपयोग की जाती है।",
            "ta": "குளிர் சங்கிலி விக்கி: இன்சுலின் கிளார்கின் 2–8°C இல் சேமிக்கப்பட வேண்டும். பயன்பாட்டில் உள்ள பென்னை 25°C இல் 28 நாட்கள் வைக்கலாம். MKT கணக்கீடு வெப்பப் பட்ஜெட் மதிப்பீட்டுக்கு பயன்படுகிறது."
        }
    },
    {
        "id": "WIKI-AE-REPORTING",
        "title": "Adverse Event Reporting — Pharmacovigilance Quick Guide",
        "type": "Wiki Article",
        "language": "EN",
        "source": "Wiki",
        "content": (
            "Pharmacovigilance Quick Guide (Wiki): Any suspected adverse event (AE) related to a Cipharma "
            "product must be reported within 24 hours of awareness. Medical Reps (MRs) must capture: "
            "patient initials, age, gender, product name, batch number if available, event description, "
            "date of onset, and outcome. Serious AEs (hospitalisation, death, life-threatening) trigger a "
            "15-day expedited report to the Central Drug Standard Control Organisation (CDSCO). "
            "Non-serious AEs are submitted quarterly. VaaniRx auto-drafts the initial case in Firestore "
            "when any AE keyword is detected during a call."
        ),
        "translations": {
            "te": "PV వికీ: ఏదైనా దుష్ప్రభావం 24 గంటల్లో నివేదించాలి. తీవ్రమైన AEలు CDSCO కి 15 రోజుల్లో పంపాలి. VaaniRx కాల్ సమయంలో AE మాటలు విన్నప్పుడు డ్రాఫ్ట్ కేస్ తయారు చేస్తుంది.",
            "hi": "PV विकी: किसी भी दुष्प्रभाव की रिपोर्ट 24 घंटों में करें। गंभीर AE की सूचना CDSCO को 15 दिनों में दें। VaaniRx कॉल के दौरान AE कीवर्ड सुनने पर स्वतः ड्राफ्ट केस बनाता है।",
            "ta": "PV விக்கி: எந்த பக்க விளைவும் 24 மணி நேரத்தில் அறிவிக்க வேண்டும். தீவிர AEகளை CDSCO க்கு 15 நாட்களில் அனுப்பவும். VaaniRx அழைப்பின் போது AE வார்த்தைகள் கேட்டால் தானாக வழக்கு தயாரிக்கும்."
        }
    },
    # ── Slack / Teams Thread Excerpts ─────────────────────────────────────────
    {
        "id": "SLACK-QA-2026-0127",
        "title": "Slack Thread: Hyderabad CR-04 Sensor Alarm — QA Response",
        "type": "Slack Thread",
        "language": "EN",
        "source": "Slack",
        "content": (
            "Slack #cold-chain-alerts (2026-01-27 09:14 IST): "
            "Priya [QA Lead]: 'CR-04 sensor showing 9.1°C. B-2291 pens affected. Isolate immediately per SOP-QA-017.' "
            "Ravi [Warehouse]: 'Done. Batch isolated. Logging time as 09:12 IST.' "
            "Priya [QA Lead]: 'Run STB-114 calc. If <60 min and <10°C total, we hold and investigate. Do NOT dispatch.' "
            "Ravi [Warehouse]: '45 minutes total. 9.2°C peak. Excursion within limit.' "
            "Priya [QA Lead]: 'File DEV-2026-0412. I will approve release after full review. Alert Chennai backup stock.'"
        ),
        "translations": {
            "te": "స్లాక్ థ్రెడ్ (2026-01-27): ప్రియా QA లీడ్: 'CR-04 సెన్సార్ 9.1°C చూపిస్తోంది. SOP ప్రకారం వెంటనే వేరుచేయండి.' రవి వేర్‌హౌస్: '45 నిమిషాలు, 9.2°C గరిష్ఠం. STB-114 పరిమితిలో ఉంది.' ప్రియా: 'DEV-2026-0412 ఫైల్ చేయండి.'",
            "hi": "स्लैक थ्रेड (2026-01-27): प्रिया QA लीड: 'CR-04 सेंसर 9.1°C दिखा रहा है। SOP के अनुसार तुरंत अलग करें।' रवि वेयरहाउस: '45 मिनट, 9.2°C पीक। STB-114 सीमा में।' प्रिया: 'DEV-2026-0412 फाइल करें।'",
            "ta": "ஸ்லாக் த்ரெட் (2026-01-27): பிரியா QA லீட்: 'CR-04 சென்சார் 9.1°C காட்டுகிறது. SOP படி உடனடியாக தனிமைப்படுத்தவும்.' ரவி: '45 நிமிடங்கள், 9.2°C உச்சம். STB-114 வரம்பில் உள்ளது.' பிரியா: 'DEV-2026-0412 தாக்கல் செய்யவும்.'"
        }
    },
    {
        "id": "TEAMS-QA-NIGHTSHIFT-2025",
        "title": "Teams: QA Night-Shift Note — Cold Room CR-04 Clearance",
        "type": "Teams",
        "language": "EN",
        "source": "Teams",
        "content": (
            "MS Teams #qa-night-desk (2025-11-18 02:14 IST — Night Shift QA Note): "
            "Priya [QA Lead, Night Duty]: 'CR-04 door seal replacement completed at 23:45 IST post DEV-0388 CAPA action. "
            "Sensor re-calibrated and verified against reference thermometer — delta <0.2°C acceptable. "
            "Cold room stable at 4.1°C for 3 consecutive hours. No further excursions. "
            "Batch B-2291 cleared for morning dispatch pending final QA release sign-off. "
            "STB-114 stability budget fully intact. CAPA-2025-041 closure confirmed.' "
            "Night Supervisor [Ravi]: 'Logged at 02:14 IST. Signing off for morning handover.'"
        ),
        "snippet": (
            "Teams QA night-shift note (Nov 2025): Post DEV-0388 CAPA — CR-04 door seal replaced, sensor re-calibrated "
            "(delta <0.2°C). Cold room stable at 4.1°C for 3h. Batch B-2291 cleared for morning dispatch. "
            "STB-114 stability budget intact. Priya signed off at 02:14 IST."
        ),
        "keywords": ["teams", "night shift", "qa note", "cr-04", "cold room", "b-2291", "priya", "dispatch",
                     "sensor", "calibration", "capa", "dev-0388", "clearance", "night desk"],
        "translations": {
            "te": "టీమ్స్ QA రాత్రి షిఫ్ట్ నోట్ (నవంబర్ 2025): DEV-0388 CAPA తర్వాత CR-04 డోర్ సీల్ 23:45 IST కు మార్చారు. సెన్సార్ క్యాలిబ్రేషన్ ధృవీకరించారు. కోల్డ్ రూమ్ 3 గంటలు 4.1°C లో స్థిరంగా ఉంది. B-2291 ఉదయం డిస్పాచ్‌కు క్లియర్ చేయబడింది. ప్రియా 02:14 IST కు సైన్ ఆఫ్ చేశారు.",
            "hi": "Teams QA रात्रि पाली नोट (नवंबर 2025): DEV-0388 CAPA के बाद CR-04 दरवाज़े की सील 23:45 IST पर बदली गई। सेंसर पुनः कैलिब्रेट किया गया। कोल्ड रूम 3 घंटे 4.1°C पर स्थिर। B-2291 सुबह डिस्पैच के लिए क्लियर। प्रिया ने 02:14 IST पर साइन ऑफ किया।",
            "ta": "Teams QA இரவு பாளி குறிப்பு (நவம்பர் 2025): DEV-0388 CAPA பிறகு CR-04 கதவு சீல் 23:45 IST-ல் மாற்றப்பட்டது. சென்சார் மீண்டும் அளவீடு செய்யப்பட்டது. குளிர் அறை 3 மணி நேரம் 4.1°C-ல் நிலையாக இருந்தது. B-2291 காலை அனுப்புதலுக்கு அனுமதிக்கப்பட்டது. பிரியா 02:14 IST-ல் கையெழுத்திட்டார்."
        }
    },
    {
        "id": "TEAMS-MR-2026-0210",
        "title": "Teams Message: MR Report — Insulin Rash Adverse Event",
        "type": "Teams Thread",
        "language": "EN",
        "source": "Teams",
        "content": (
            "MS Teams #mr-field-reports (2026-02-10 14:32 IST): "
            "Suresh [Medical Rep, Chennai]: 'Patient RS, 54F, reported severe skin rash at injection site "
            "within 2 hours of Insulin Glargine Pen (batch B-2240) use. Redness, swelling, Grade 2 reaction. "
            "No hospitalisation. Product not recalled yet. Logging as AE per PV SOP.' "
            "Dr. Kumar [Medical Affairs]: 'Captured. File AE case immediately. Batch B-2240 flagged for PV review. "
            "15-day expedited timeline starts from today.'"
        ),
        "translations": {
            "te": "టీమ్స్ మెసేజ్ (2026-02-10): సురేష్ MR, చెన్నై: 'పేషెంట్ RS, 54F, ఇన్సులిన్ పెన్ (B-2240) వాడడంతో చేతికి తీవ్రమైన దద్దుర్లు వచ్చాయి. AE గా నమోదు చేస్తున్నాను.' డాక్టర్ కుమార్: 'వెంటనే AE కేస్ ఫైల్ చేయండి.'",
            "hi": "टीम्स मैसेज (2026-02-10): सुरेश MR, चेन्नई: 'मरीज़ RS, 54F को इंसुलिन पेन (B-2240) से इंजेक्शन साइट पर गंभीर दाने आए। AE के रूप में दर्ज कर रहे हैं।' डॉ. कुमार: 'तुरंत AE केस फाइल करें।'",
            "ta": "Teams செய்தி (2026-02-10): சுரேஷ் MR, சென்னை: 'நோயாளி RS, 54F இந்சுலின் பென் (B-2240) பயன்படுத்திய பிறகு தீவிர தோல் அலர்ஜி ஏற்பட்டது. AE என பதிவு செய்கிறேன்.' டாக்டர் குமார்: 'உடனடியாக AE வழக்கு தாக்கல் செய்யவும்.'"
        }
    },
    # ════════════════════════════════════════════════════════════════════════════
    # VACCINES — Covaxin · BCG · MMR
    # ════════════════════════════════════════════════════════════════════════════

    # ── Vaccine Storage & Cold-Chain SOP ─────────────────────────────────────
    {
        "id": "SOP-VAC-001 §4.1",
        "title": "Vaccine Cold-Chain Storage & Handling SOP — Covaxin / BCG / MMR",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-VAC-001 §4.1: All vaccines (Covaxin, BCG, MMR) must be stored at 2–8°C in designated "
            "vaccine refrigerators. Covaxin (BBV152) must never be frozen; freeze damage is irreversible. "
            "BCG (live attenuated) must be stored away from light at 2–8°C and used within 6 hours of reconstitution. "
            "MMR must be stored at 2–8°C or colder (−15°C to −25°C for long-term). "
            "Shake test must be performed on all liquid vaccines before each use. "
            "Discard open vials at end of each session per immunisation programme guidelines. "
            "Cold-chain breach (>8°C for >60 min) triggers mandatory vaccine discard and QA deviation."
        ),
        "translations": {
            "te": "SOP-VAC-001 §4.1: Covaxin, BCG, MMR టీకాలు 2–8°C లో నిల్వ చేయాలి. Covaxin ను గడ్డకట్టించకూడదు. BCG పున:నిర్మాణం తర్వాత 6 గంటల్లో వాడాలి. MMR ని −15°C నుండి −25°C లో దీర్ఘకాలం నిల్వ చేయవచ్చు. శేక్ పరీక్ష ప్రతి వాడకానికి ముందు తప్పనిసరి. కోల్డ్ చైన్ తప్పిపోతే తప్పనిసరిగా వేస్ట్ చేయాలి.",
            "hi": "SOP-VAC-001 §4.1: Covaxin, BCG, MMR टीकों को 2–8°C पर संग्रहीत करें। Covaxin को फ्रीज़ न करें। BCG पुनर्गठन के 6 घंटों में उपयोग करें। MMR को −15°C से −25°C पर दीर्घकालिक रखा जा सकता है। हर उपयोग से पहले शेक टेस्ट अनिवार्य। कोल्ड चेन उल्लंघन पर टीके को नष्ट करें।",
            "ta": "SOP-VAC-001 §4.1: Covaxin, BCG, MMR தடுப்பூசிகளை 2–8°C இல் சேமிக்கவும். Covaxin ஐ உறைக்க வைக்கக்கூடாது. BCG கரைத்த 6 மணி நேரத்தில் பயன்படுத்தவும். MMR ஐ −15°C முதல் −25°C வரை நீண்ட காலம் வைக்கலாம். ஒவ்வொரு பயன்பாட்டுக்கு முன்பும் குலுக்கல் பரிசோதனை கட்டாயம்."
        }
    },
    # ── Vaccine Adverse Event SOP ─────────────────────────────────────────────
    {
        "id": "SOP-VAC-AE-002",
        "title": "Adverse Event Following Immunisation (AEFI) Reporting SOP",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-VAC-AE-002: Adverse Events Following Immunisation (AEFI) must be classified and reported "
            "per CDSCO guidelines. Minor AEFIs (fever <38.5°C, local redness, mild pain) — log and monitor. "
            "Serious AEFIs (anaphylaxis, convulsion, encephalopathy, hospitalisation) — notify district immunisation "
            "officer within 24 hours and CDSCO within 15 days. "
            "Causality assessment must follow WHO AEFI causality algorithm. "
            "VaaniRx auto-drafts AEFI case in Firestore upon detection of AEFI keywords in field calls."
        ),
        "translations": {
            "te": "SOP-VAC-AE-002: AEFI లను CDSCO మార్గదర్శకాల ప్రకారం వర్గీకరించి నివేదించాలి. అనాఫిలాక్సిస్, మూర్ఛ వంటి తీవ్రమైన AEFIలను 24 గంటల్లో జిల్లా అధికారికి మరియు 15 రోజుల్లో CDSCOకి తెలియజేయాలి. VaaniRx AEFI కీవర్డ్ విన్నప్పుడు కేస్ డ్రాఫ్ట్ చేస్తుంది.",
            "hi": "SOP-VAC-AE-002: AEFI को CDSCO दिशानिर्देशों के अनुसार वर्गीकृत करें। गंभीर AEFI (एनाफिलेक्सिस, दौरे) की सूचना 24 घंटे में जिला अधिकारी को और 15 दिनों में CDSCO को दें। VaaniRx AEFI कीवर्ड पर केस ड्राफ्ट करता है।",
            "ta": "SOP-VAC-AE-002: AEFIகளை CDSCO வழிகாட்டுதல்களின்படி வகைப்படுத்தவும். தீவிர AEFIகளை 24 மணி நேரத்தில் மாவட்ட அதிகாரிக்கும் 15 நாட்களில் CDSCOவிற்கும் தெரிவிக்கவும். VaaniRx AEFI வார்த்தைகள் கேட்டால் வழக்கு தயாரிக்கும்."
        }
    },
    # ── Vaccine Dispensing SOP ────────────────────────────────────────────────
    {
        "id": "SOP-VAC-DISP-003",
        "title": "Vaccine Dispensing & Administration SOP — Reconstitution & Dose Prep",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-VAC-DISP-003: Vaccine preparation steps: "
            "1. Verify vaccine vial label — name, batch, expiry, VVM (Vaccine Vial Monitor) status before use. "
            "2. BCG reconstitution: add supplied diluent only; mix gently, do not shake vigorously. "
            "3. MMR reconstitution: add diluent, use immediately — discard after 6 hours or end of session. "
            "4. Covaxin: pre-filled or single-dose vial; gently swirl before withdrawal; do not pool vials. "
            "5. Record batch number, VVM stage, and time of opening in immunisation register. "
            "6. Dispose of used vials in puncture-proof red sharps bin per BMW Rules 2016."
        ),
        "translations": {
            "te": "SOP-VAC-DISP-003: టీకా తయారీ దశలు: లేబుల్, బ్యాచ్, గడువు మరియు VVM స్థితిని పరీక్షించండి. BCG ని సరఫరా చేసిన డైల్యూయెంట్‌తో మాత్రమే కలపండి. MMR కలిపిన 6 గంటల్లో వాడాలి. Covaxin ను తేలికగా తిప్పి వాడండి. BMW నియమాల ప్రకారం వాడిన వయల్స్‌ను పారవేయండి.",
            "hi": "SOP-VAC-DISP-003: टीका तैयारी: लेबल, बैच, समाप्ति और VVM स्थिति जांचें। BCG को केवल आपूर्ति किए डाइल्यूएंट से मिलाएं। MMR मिलाने के 6 घंटों में उपयोग करें। Covaxin को हल्के से घुमाकर उपयोग करें। BMW नियमों के अनुसार उपयोग की गई शीशियां नष्ट करें।",
            "ta": "SOP-VAC-DISP-003: தடுப்பூசி தயாரிப்பு: லேபிள், தொகுதி, காலாவதி மற்றும் VVM நிலை சரிபார்க்கவும். BCG ஐ வழங்கப்பட்ட திரவத்தில் மட்டும் கரைக்கவும். MMR கரைத்த 6 மணி நேரத்தில் பயன்படுத்தவும். BMW விதிகளின்படி பயன்படுத்திய வீல்களை அகற்றவும்."
        }
    },
    # ── Vaccine CAPA ──────────────────────────────────────────────────────────
    {
        "id": "CAPA-VAC-2025-018",
        "title": "CAPA: Covaxin Freeze Damage Incident — Delhi Hub",
        "type": "CAPA Ticket",
        "language": "EN",
        "source": "CAPA",
        "content": (
            "CAPA-VAC-2025-018: 240 vials of Covaxin (Batch CV-1142) at Delhi ILR unit were exposed to "
            "−2°C for 3 hours due to thermostat malfunction. Shake test confirmed freeze damage. "
            "Corrective action: immediate quarantine and destruction of affected vials per NVBDCP guidelines. "
            "Preventive action: dual-probe temperature monitoring with auto-alarm installed on all ILR units. "
            "Loss reported to district cold-chain officer. Status: CLOSED. QA verified 2025-11-20."
        ),
        "translations": {
            "te": "CAPA-VAC-2025-018: Delhi ILR లో Covaxin (CV-1142) −2°C కి 3 గంటలు బాధపడ్డాయి. శేక్ పరీక్ష ద్వారా గడ్డకట్టిన నష్టం ధృవీకరించబడింది. 240 వయల్స్ తక్షణం నాశనం చేయబడ్డాయి. ద్వంద్వ-ప్రోబ్ అలారం సిస్టమ్ అమర్చారు. స్థితి: మూసివేయబడింది.",
            "hi": "CAPA-VAC-2025-018: दिल्ली ILR में Covaxin (CV-1142) −2°C पर 3 घंटे रही। शेक टेस्ट से फ्रीज डैमेज की पुष्टि। 240 शीशियां नष्ट। दोहरे प्रोब अलार्म सिस्टम लगाया। स्थिति: बंद।",
            "ta": "CAPA-VAC-2025-018: டெல்லி ILR இல் Covaxin (CV-1142) −2°C இல் 3 மணி நேரம் வெளிப்பட்டது. குலுக்கல் பரிசோதனையில் உறை சேதம் உறுதி. 240 வீல்கள் அழிக்கப்பட்டன. இரட்டை ஆய்வு அலார்ம் நிறுவப்பட்டது. நிலை: மூடப்பட்டது."
        }
    },

    # ════════════════════════════════════════════════════════════════════════════
    # BIOLOGICS — Adalimumab (Humira) · Trastuzumab (Herceptin)
    # ════════════════════════════════════════════════════════════════════════════

    # ── Biologic Storage SOP ──────────────────────────────────────────────────
    {
        "id": "SOP-BIO-001 §5.2",
        "title": "Biologic Cold-Chain Storage SOP — Adalimumab & Trastuzumab",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-BIO-001 §5.2: Adalimumab (Humira) and Trastuzumab (Herceptin) are biologic monoclonal "
            "antibodies requiring strict 2–8°C refrigeration throughout the supply chain. "
            "Adalimumab: may be kept at room temperature (max 25°C) for up to 14 days once removed from "
            "refrigerator; must be discarded if not used within 14 days. Never freeze. "
            "Trastuzumab (lyophilised vial): store at 2–8°C; reconstituted solution stable for 48 hours at 2–8°C "
            "or 6 hours at room temperature. Protect from light. "
            "Any excursion >8°C for >2 hours triggers mandatory quarantine and stability evaluation."
        ),
        "translations": {
            "te": "SOP-BIO-001 §5.2: Adalimumab మరియు Trastuzumab మోనోక్లోనల్ యాంటీబాడీలు 2–8°C లో నిల్వ చేయాలి. Adalimumab రిఫ్రిజిరేటర్ నుండి తీసిన తర్వాత 25°C వద్ద 14 రోజుల వరకు ఉంచవచ్చు. గడ్డకట్టించకూడదు. Trastuzumab పున:నిర్మాణం తర్వాత 48 గంటలు 2–8°C లో ఉంచవచ్చు.",
            "hi": "SOP-BIO-001 §5.2: Adalimumab और Trastuzumab मोनोक्लोनल एंटीबॉडी 2–8°C पर संग्रहीत करें। Adalimumab को रेफ्रिजरेटर से निकालने के बाद 25°C पर 14 दिनों तक रखा जा सकता है। फ्रीज़ न करें। Trastuzumab पुनर्गठन के बाद 48 घंटे 2–8°C पर स्थिर।",
            "ta": "SOP-BIO-001 §5.2: Adalimumab மற்றும் Trastuzumab மோனோக்லோனல் ஆன்டிபாடிகளை 2–8°C இல் சேமிக்கவும். Adalimumab ஐ குளிர்சாதன பெட்டியிலிருந்து எடுத்த பிறகு 25°C இல் 14 நாட்கள் வைக்கலாம். உறைக்க வைக்கக்கூடாது. Trastuzumab கரைத்த பிறகு 48 மணி நேரம் 2–8°C இல் நிலையானது."
        }
    },
    # ── Biologic AE SOP ───────────────────────────────────────────────────────
    {
        "id": "SOP-BIO-AE-002",
        "title": "Biologic Adverse Event SOP — Infusion Reactions & Immunogenicity",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-BIO-AE-002: Biologic therapies carry risk of infusion reactions and immunogenicity. "
            "Adalimumab: watch for injection-site reactions (redness, swelling, pain), serious infections, "
            "and demyelinating disorders. Report all serious AEs to CDSCO within 15 days. "
            "Trastuzumab: cardiac toxicity monitoring mandatory — baseline LVEF before therapy and every 3 months. "
            "Infusion reactions (fever, chills, dyspnoea during infusion) — stop infusion immediately, "
            "administer antihistamine + corticosteroid, notify oncologist. "
            "All biologic AEs must be entered into the VaaniRx PVMS case system within 24 hours."
        ),
        "translations": {
            "te": "SOP-BIO-AE-002: Adalimumab ఇంజెక్షన్ సైట్ రియాక్షన్లు, తీవ్రమైన ఇన్ఫెక్షన్లు గమనించండి. Trastuzumab తో గుండె సంరక్షణ అవసరం — ప్రతి 3 నెలలకు LVEF పరీక్ష. ఇన్ఫ్యూజన్ రియాక్షన్ వస్తే వెంటనే ఆపి యాంటీహిస్టమైన్ ఇవ్వండి. 24 గంటల్లో PVMS లో నమోదు చేయండి.",
            "hi": "SOP-BIO-AE-002: Adalimumab इंजेक्शन साइट प्रतिक्रियाएं, गंभीर संक्रमण देखें। Trastuzumab के साथ हृदय निगरानी अनिवार्य — हर 3 महीने LVEF जांच। इन्फ्यूजन प्रतिक्रिया पर तुरंत रोकें, एंटीहिस्टामाइन दें। 24 घंटों में PVMS में दर्ज करें।",
            "ta": "SOP-BIO-AE-002: Adalimumab ஊசி தள எதிர்வினைகள், தீவிர நோய்த்தொற்றுகளை கவனிக்கவும். Trastuzumab உடன் இதய கண்காணிப்பு கட்டாயம் — ஒவ்வொரு 3 மாதத்திலும் LVEF பரிசோதனை. உட்செலுத்தல் எதிர்வினை வந்தால் உடனடியாக நிறுத்தி ஆன்டிஹிஸ்டமின் கொடுங்கள்."
        }
    },
    # ── Biologic CAPA ─────────────────────────────────────────────────────────
    {
        "id": "CAPA-BIO-2026-007",
        "title": "CAPA: Trastuzumab Excursion — Mumbai Oncology Hub",
        "type": "CAPA Ticket",
        "language": "EN",
        "source": "CAPA",
        "content": (
            "CAPA-BIO-2026-007: 18 vials of Trastuzumab (Batch TZ-0891, 440 mg) at Mumbai oncology hub "
            "experienced temperature excursion to 11.2°C for 90 minutes due to refrigerator compressor failure. "
            "Excursion exceeded SOP-BIO-001 §5.2 allowable limit (>8°C for >2 hours boundary approached). "
            "Corrective action: vials quarantined; stability assessment pending manufacturer guidance. "
            "Preventive action: redundant cold-room unit activated; compressor PM frequency increased to monthly. "
            "Patient therapies rescheduled. Status: OPEN — awaiting stability result."
        ),
        "translations": {
            "te": "CAPA-BIO-2026-007: Mumbai లో Trastuzumab (TZ-0891) 90 నిమిషాలు 11.2°C కి చేరింది. కంప్రెసర్ వైఫల్యం వల్ల. 18 వయల్స్ క్వారంటైన్. బ్యాకప్ యూనిట్ సక్రియం. స్థితి: ఓపెన్.",
            "hi": "CAPA-BIO-2026-007: मुंबई में Trastuzumab (TZ-0891) 90 मिनट के लिए 11.2°C तक पहुंची। कंप्रेसर विफलता से। 18 शीशियां क्वारंटीन। बैकअप यूनिट सक्रिय। स्थिति: खुला।",
            "ta": "CAPA-BIO-2026-007: மும்பையில் Trastuzumab (TZ-0891) 90 நிமிடங்கள் 11.2°C ஐ தாக்கியது. கம்ப்ரசர் செயலிழப்பால். 18 வீல்கள் தனிமைப்படுத்தப்பட்டன. மேலதிக குளிரூட்டல் அலகு இயக்கப்பட்டது. நிலை: திறந்தது."
        }
    },

    # ════════════════════════════════════════════════════════════════════════════
    # BLOOD PRODUCTS — FFP · Platelets · Red Blood Cells
    # ════════════════════════════════════════════════════════════════════════════

    # ── Blood Products Storage SOP ────────────────────────────────────────────
    {
        "id": "SOP-BB-001 §3.2",
        "title": "Blood Bank Cold-Chain Storage SOP — FFP, Platelets, RBCs",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-BB-001 §3.2: Blood component storage requirements: "
            "Red Blood Cells (RBCs/PRBC): 1–6°C in validated blood bank refrigerator; shelf life 35–42 days "
            "depending on anticoagulant (CPDA-1 or SAG-M). Continuous agitation not required. "
            "Fresh Frozen Plasma (FFP): −18°C or colder; shelf life 12 months; thaw at 37°C water bath for 30 min. "
            "Platelets: 20–24°C with continuous gentle agitation (60 rpm); shelf life 5 days maximum. "
            "Any temperature excursion triggers immediate quarantine, compatibility check suspension, "
            "and mandatory transfusion medicine physician review before use."
        ),
        "translations": {
            "te": "SOP-BB-001 §3.2: RBC లు 1–6°C లో 35–42 రోజులు నిల్వ చేయాలి. FFP −18°C కంటే చల్లగా 12 నెలలు నిల్వ చేయాలి; 37°C నీటిలో 30 నిమిషాలు కరగాలి. ప్లేట్లెట్స్ 20–24°C లో నిరంతర కదలికతో 5 రోజులు ఉంచాలి. ఏదైనా వ్యత్యాసంపై తక్షణం క్వారంటైన్.",
            "hi": "SOP-BB-001 §3.2: RBC को 1–6°C पर 35–42 दिन रखें। FFP को −18°C पर 12 महीने रखें; 37°C पानी में 30 मिनट पिघलाएं। प्लेटलेट्स 20–24°C पर निरंतर हलचल के साथ 5 दिन। किसी भी विचलन पर तत्काल क्वारंटीन।",
            "ta": "SOP-BB-001 §3.2: RBC களை 1–6°C இல் 35–42 நாட்கள் சேமிக்கவும். FFP ஐ −18°C இல் 12 மாதங்கள் சேமிக்கவும்; 37°C தண்ணீரில் 30 நிமிடம் கரைக்கவும். ப்ளேட்லெட்டுகளை 20–24°C இல் தொடர்ந்து அசைத்து 5 நாட்கள் வைக்கவும். எந்த வெப்பநிலை மாற்றத்திலும் தனிமைப்படுத்தவும்."
        }
    },
    # ── Blood Transfusion AE SOP ──────────────────────────────────────────────
    {
        "id": "SOP-BB-AE-002",
        "title": "Transfusion Reaction Reporting & Management SOP",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-BB-AE-002: Transfusion reactions must be identified and acted upon immediately. "
            "Acute Haemolytic Reaction (ABO incompatibility): stop transfusion immediately, maintain IV access, "
            "notify physician stat, send blood bank sample for repeat cross-match, monitor renal function. "
            "Febrile Non-Haemolytic Reaction (FNHTR): stop transfusion, give paracetamol, monitor temperature. "
            "Transfusion-Associated Circulatory Overload (TACO): sit patient upright, diuretic, O2. "
            "All transfusion reactions must be reported to the blood bank within 1 hour "
            "and to CDSCO haemovigilance within 7 days using Form HV-1."
        ),
        "translations": {
            "te": "SOP-BB-AE-002: తీవ్రమైన హీమోలైటిక్ రియాక్షన్: వెంటనే ట్రాన్స్ఫ్యూజన్ ఆపి వైద్యుడిని పిలవండి. FNHTR: పారాసెటమాల్ ఇవ్వండి. TACO: రోగిని నిటారుగా కూర్చోబెట్టి O2 ఇవ్వండి. 1 గంట లోపు బ్లడ్ బ్యాంకుకు మరియు 7 రోజుల్లో CDSCO HV-1 ఫారంలో నివేదించండి.",
            "hi": "SOP-BB-AE-002: तीव्र हेमोलिटिक प्रतिक्रिया: तुरंत ट्रांसफ्यूजन रोकें, चिकित्सक को बुलाएं। FNHTR: पैरासिटामोल दें। TACO: मरीज़ को सीधे बैठाएं, O2 दें। 1 घंटे में ब्लड बैंक और 7 दिनों में CDSCO HV-1 फॉर्म पर रिपोर्ट करें।",
            "ta": "SOP-BB-AE-002: தீவிர ஹீமோலிட்டிக் எதிர்வினை: உடனடியாக மாற்றீட்டை நிறுத்தி மருத்துவரை அழைக்கவும். FNHTR: பாரசிட்டமால் கொடுங்கள். TACO: நோயாளியை நேரே உட்காரவை, O2 கொடுங்கள். 1 மணி நேரத்தில் இரத்த வங்கிக்கும் 7 நாட்களில் CDSCO HV-1 படிவத்திலும் அறிவிக்கவும்."
        }
    },
    # ── Blood Product Compatibility & Dispensing SOP ──────────────────────────
    {
        "id": "SOP-BB-DISP-003",
        "title": "Blood Product Compatibility Check & Dispensing SOP",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-BB-DISP-003: Pre-transfusion compatibility testing requirements: "
            "1. Verify patient ABO/Rh group from two independent samples before first transfusion. "
            "2. Cross-match test (serological or electronic) must be completed before each RBC unit issue. "
            "3. FFP and platelets: ABO-compatible preferred; cross-match not mandatory but Rh-matched for Rh-negative females. "
            "4. Issue blood using validated blood issue checklist: patient ID, blood group, unit number, expiry. "
            "5. Irradiated blood required for immunocompromised patients (BMT, haematological malignancy). "
            "6. CMV-negative blood required for seronegative pregnant/immunocompromised patients."
        ),
        "translations": {
            "te": "SOP-BB-DISP-003: ట్రాన్స్ఫ్యూజన్ ముందు: రెండు స్వతంత్ర సాంపుల్స్ నుండి ABO/Rh గ్రూప్ ధృవీకరించండి. ప్రతి RBC యూనిట్‌కు క్రాస్-మ్యాచ్ తప్పనిసరి. రోగి ID, బ్లడ్ గ్రూప్, యూనిట్ నంబర్ చెక్‌లిస్ట్‌లో నమోదు చేయండి.",
            "hi": "SOP-BB-DISP-003: ट्रांसफ्यूजन से पहले: दो स्वतंत्र नमूनों से ABO/Rh समूह सत्यापित करें। प्रत्येक RBC यूनिट के लिए क्रॉस-मैच अनिवार्य। रोगी ID, रक्त समूह, यूनिट नंबर चेकलिस्ट में दर्ज करें।",
            "ta": "SOP-BB-DISP-003: மாற்றீட்டுக்கு முன்: இரண்டு சுயாதீன மாதிரிகளில் ABO/Rh குழு சரிபார்க்கவும். ஒவ்வொரு RBC அலகுக்கும் குறுக்கு-பொருத்தம் கட்டாயம். நோயாளி ID, இரத்த வகை, அலகு எண் சரிபார்ப்புப் பட்டியலில் பதிவு செய்யவும்."
        }
    },
    # ── Blood Product CAPA ────────────────────────────────────────────────────
    {
        "id": "CAPA-BB-2025-032",
        "title": "CAPA: Platelet Agitator Failure — Chennai Blood Bank",
        "type": "CAPA Ticket",
        "language": "EN",
        "source": "CAPA",
        "content": (
            "CAPA-BB-2025-032: Platelet agitator in Chennai blood bank stopped functioning on 2025-09-14 "
            "at 02:30 hours. 8 platelet units remained static for 4 hours before alarm detection. "
            "Transfusion medicine physician assessed units — pH testing confirmed viability marginally acceptable "
            "but transfusion was deferred as a precaution. Corrective action: backup agitator unit procured. "
            "Preventive action: agitator functionality added to daily equipment check log (SOP-BB-EQ-005). "
            "Staff trained on manual agitation protocol as interim measure. Status: CLOSED. Verified 2025-10-01."
        ),
        "translations": {
            "te": "CAPA-BB-2025-032: Chennai బ్లడ్ బ్యాంకులో ప్లేట్లెట్ అజిటేటర్ 4 గంటలు ఆగింది. 8 యూనిట్లు అలాగే ఉన్నాయి. pH పరీక్ష సరిపోయినా జాగ్రత్తగా ట్రాన్స్ఫ్యూజన్ వాయిదా వేశారు. బ్యాకప్ అజిటేటర్ కొనుగోలు చేశారు. స్థితి: మూసివేయబడింది.",
            "hi": "CAPA-BB-2025-032: चेन्नई ब्लड बैंक में प्लेटलेट एगिटेटर 4 घंटे बंद रहा। 8 यूनिटें स्थिर रहीं। pH परीक्षण सामान्य था लेकिन सावधानी से ट्रांसफ्यूजन स्थगित। बैकअप एगिटेटर खरीदा गया। स्थिति: बंद।",
            "ta": "CAPA-BB-2025-032: சென்னை இரத்த வங்கியில் ப்ளேட்லெட் அசைவி 4 மணி நேரம் நின்றது. 8 அலகுகள் நிலையாக இருந்தன. pH பரிசோதனை சாதாரணமாக இருந்தாலும் மாற்றீடு ஒத்திவைக்கப்பட்டது. மேலதிக அசைவி வாங்கப்பட்டது. நிலை: மூடப்பட்டது."
        }
    },

    # ════════════════════════════════════════════════════════════════════════════
    # ONCOLOGY DRUGS — Paclitaxel · Carboplatin · 5-Fluorouracil (5-FU)
    # ════════════════════════════════════════════════════════════════════════════

    # ── Oncology Storage SOP ──────────────────────────────────────────────────
    {
        "id": "SOP-ONC-001 §6.1",
        "title": "Cytotoxic Drug Storage & Handling SOP — Paclitaxel, Carboplatin, 5-FU",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-ONC-001 §6.1: Cytotoxic drugs require dedicated, clearly labelled storage segregated from "
            "non-cytotoxic medications. "
            "Paclitaxel (Taxol): store at room temperature (15–30°C), protected from light; "
            "stable for 27 hours at room temperature once diluted in NS or D5W. "
            "Carboplatin: store at room temperature, protect from light; reconstituted solution stable 8 hours. "
            "5-Fluorouracil (5-FU): store at 15–25°C, protect from light; "
            "if precipitate forms at refrigerator temperature, warm to 60°C and re-dissolve before use. "
            "Cytotoxic spill kit must be accessible within 5 metres of all preparation areas."
        ),
        "translations": {
            "te": "SOP-ONC-001 §6.1: సైటోటాక్సిక్ మందులు ప్రత్యేక నిల్వ ప్రాంతంలో ఉండాలి. Paclitaxel 15–30°C లో ఉంచాలి; కరిగించిన తర్వాత 27 గంటలు స్థిరంగా ఉంటుంది. Carboplatin పున:నిర్మాణం తర్వాత 8 గంటలు. 5-FU 15–25°C లో ఉంచాలి; అవక్షేపం వస్తే 60°C కి వేడి చేయండి. 5 మీటర్ల దూరంలో స్పిల్ కిట్ అవసరం.",
            "hi": "SOP-ONC-001 §6.1: साइटोटॉक्सिक दवाएं अलग भंडारण में रखें। Paclitaxel 15–30°C पर; पतला करने के बाद 27 घंटे स्थिर। Carboplatin पुनर्गठन के बाद 8 घंटे। 5-FU 15–25°C पर; अवक्षेप आने पर 60°C पर गर्म करें। 5 मीटर के भीतर स्पिल किट आवश्यक।",
            "ta": "SOP-ONC-001 §6.1: சைட்டோடாக்சிக் மருந்துகளை தனி சேமிப்பில் வைக்கவும். Paclitaxel 15–30°C இல்; கரைத்த பிறகு 27 மணி நேரம் நிலையானது. Carboplatin மறுகட்டமைப்புக்கு பிறகு 8 மணி நேரம். 5-FU 15–25°C இல்; படிவம் உருவானால் 60°C இல் சூடாக்கவும். 5 மீட்டர் உள்ளே கசிவு தொகுப்பு தேவை."
        }
    },
    # ── Cytotoxic AE SOP ──────────────────────────────────────────────────────
    {
        "id": "SOP-ONC-AE-002",
        "title": "Cytotoxic Drug Adverse Event & Spill Management SOP",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-ONC-AE-002: Cytotoxic adverse events and occupational spill management. "
            "Patient AEs — Paclitaxel: hypersensitivity reactions (Grade 3–4) — stop infusion immediately, "
            "give dexamethasone + diphenhydramine + ranitidine, resuscitate if needed. "
            "Carboplatin: anaphylaxis risk on re-exposure — have adrenaline available. "
            "5-FU: cardiotoxicity (chest pain, ECG changes) — discontinue immediately, cardiology review. "
            "Cytotoxic spill procedure: evacuate 2-metre radius, wear double gloves + gown + N95 + goggles, "
            "absorb with spill kit, decontaminate with 1% sodium hypochlorite, dispose in cytotoxic waste bag. "
            "Report occupational exposure to occupational health unit within 2 hours."
        ),
        "translations": {
            "te": "SOP-ONC-AE-002: Paclitaxel హైపర్‌సెన్సిటివిటీ: వెంటనే ఆపి dexamethasone+diphenhydramine ఇవ్వండి. Carboplatin అనాఫిలాక్సిస్: ఎప్పుడూ adrenaline సిద్ధంగా ఉంచండి. 5-FU కార్డియోటాక్సిసిటీ: వెంటనే ఆపి కార్డియాలజీ సంప్రదించండి. స్పిల్: 2 మీటర్ల ప్రాంతాన్ని ఖాళీ చేసి PPE వేసుకుని 1% హైపోక్లోరైట్ తో శుభ్రం చేయండి.",
            "hi": "SOP-ONC-AE-002: Paclitaxel अतिसंवेदनशीलता: तुरंत रोकें, dexamethasone+diphenhydramine दें। Carboplatin एनाफिलेक्सिस: हमेशा adrenaline तैयार रखें। 5-FU कार्डियोटॉक्सिसिटी: तुरंत बंद करें। स्पिल: 2 मीटर क्षेत्र खाली करें, PPE पहनें, 1% हाइपोक्लोराइट से साफ करें।",
            "ta": "SOP-ONC-AE-002: Paclitaxel அதி உணர்திறன்: உடனடியாக நிறுத்தி dexamethasone+diphenhydramine கொடுங்கள். Carboplatin அனாஃபிலாக்சிஸ்: எப்போதும் adrenaline தயாராக வைக்கவும். 5-FU இதய நச்சு: உடனடியாக நிறுத்தவும். கசிவு: 2 மீட்டர் வெளியேறி PPE அணிந்து 1% ஹைபோக்லோரைட்டால் சுத்தம் செய்யவும்."
        }
    },
    # ── Cytotoxic Dispensing SOP ──────────────────────────────────────────────
    {
        "id": "SOP-ONC-DISP-003",
        "title": "Cytotoxic Drug Preparation & Dose Verification SOP",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-ONC-DISP-003: Cytotoxic drug preparation must occur in a Class II Type B2 biological safety "
            "cabinet (BSC) in a dedicated aseptic pharmacy unit. "
            "Dose verification steps: 1. Verify oncologist prescription — patient BSA (m²), drug name, dose (mg/m² or AUC), "
            "cycle number, and date. 2. Independent pharmacist double-check of calculated dose before preparation. "
            "3. Prepare in BSC using aseptic technique; label with patient name, MRN, drug, dose, diluent, volume, "
            "rate, date, time, and 'CYTOTOXIC — HANDLE WITH CARE'. "
            "4. Transport in sealed cytotoxic transport bag. "
            "5. Administration by trained oncology nurse only; two-nurse verification at bedside."
        ),
        "translations": {
            "te": "SOP-ONC-DISP-003: సైటోటాక్సిక్ ప్రిపరేషన్ Class II BSC లో చేయాలి. BSA ఆధారంగా డోస్ లెక్కించండి. ఇద్దరు ఫార్మసిస్ట్లు ధృవీకరించాలి. లేబుల్: పేషెంట్ పేరు, MRN, మందు, డోస్, 'CYTOTOXIC' అని వేయండి. శిక్షణ పొందిన ఆంకాలజీ నర్సు మాత్రమే ఇవ్వాలి; బెడ్‌సైడ్‌లో ఇద్దరు నర్సులు ధృవీకరించాలి.",
            "hi": "SOP-ONC-DISP-003: साइटोटॉक्सिक तैयारी Class II BSC में करें। BSA के आधार पर खुराक गणना करें। दो फार्मासिस्ट सत्यापन आवश्यक। लेबल: रोगी नाम, MRN, दवा, खुराक, 'CYTOTOXIC' लगाएं। केवल प्रशिक्षित ऑन्कोलॉजी नर्स ही दें; बेडसाइड पर दो नर्स सत्यापन।",
            "ta": "SOP-ONC-DISP-003: சைட்டோடாக்சிக் தயாரிப்பு Class II BSC இல் செய்யவும். BSA அடிப்படையில் அளவு கணக்கிடவும். இரண்டு மருந்தாளர்கள் சரிபார்க்க வேண்டும். லேபிள்: நோயாளி பெயர், MRN, மருந்து, அளவு, 'CYTOTOXIC' குறிக்கவும். பயிற்சி பெற்ற புற்றுநோய் நர்ஸ் மட்டுமே கொடுக்கவும்; படுக்கையில் இரண்டு நர்ஸ்கள் சரிபார்க்க வேண்டும்."
        }
    },
    # ── Oncology CAPA ─────────────────────────────────────────────────────────
    {
        "id": "CAPA-ONC-2026-011",
        "title": "CAPA: 5-FU 10x Overdose Near-Miss — Bangalore Oncology Centre",
        "type": "CAPA Ticket",
        "language": "EN",
        "source": "CAPA",
        "content": (
            "CAPA-ONC-2026-011: Near-miss incident on 2026-01-05 at Bangalore Oncology Centre. "
            "5-FU dose for patient PK (MRN 882341) calculated as 2500 mg/m² (continuous infusion protocol) "
            "but transcription error resulted in 25000 mg preparation. "
            "Error caught during bedside two-nurse verification before administration — no patient harm. "
            "Root cause: verbal order transcription without read-back; handwriting ambiguity on prescription. "
            "Corrective action: all cytotoxic prescriptions mandated in electronic CPOE system only (no verbal/handwritten). "
            "Preventive action: pharmacist double-verification step formalised in SOP-ONC-DISP-003. "
            "Status: CLOSED. NABH incident report filed."
        ),
        "translations": {
            "te": "CAPA-ONC-2026-011: Bangalore లో 5-FU 10x ఓవర్‌డోజ్ నియర్-మిస్. 25000 mg తయారు చేయబడింది కానీ బెడ్‌సైడ్ వెరిఫికేషన్‌లో పట్టుకున్నారు. పేషెంట్‌కు నష్టం లేదు. CPOE ఎలక్ట్రానిక్ ప్రిస్క్రిప్షన్ మాత్రమే తప్పనిసరి. స్థితి: మూసివేయబడింది.",
            "hi": "CAPA-ONC-2026-011: बैंगलोर में 5-FU 10x ओवरडोज़ नियर-मिस। 25000 mg तैयार हुआ लेकिन बेडसाइड सत्यापन में पकड़ा गया। मरीज़ को नुकसान नहीं। केवल CPOE इलेक्ट्रॉनिक प्रिस्क्रिप्शन अनिवार्य। स्थिति: बंद।",
            "ta": "CAPA-ONC-2026-011: பெங்களூரில் 5-FU 10x அதிகளவு நியர்-மிஸ். 25000 mg தயாரிக்கப்பட்டது ஆனால் படுக்கை சரிபார்ப்பில் பிடிக்கப்பட்டது. நோயாளிக்கு பாதிப்பு இல்லை. CPOE மின்னணு மருந்து சீட்டு மட்டுமே கட்டாயம். நிலை: மூடப்பட்டது."
        }
    },

    # ── Batch Records ─────────────────────────────────────────────────────────
    {
        "id": "BPR-B2291",
        "title": "Batch Production Record — B-2291 Insulin Glargine Pens",
        "type": "Batch Record",
        "language": "EN",
        "source": "Batch Records",
        "content": (
            "Batch Production Record B-2291: Product: Insulin Glargine Pen Injectors 300U/3mL. "
            "Manufactured: 2026-01-15. Expiry: 2027-01-14. Quantity: 4,200 units. "
            "Manufacturing site: Cipharma Biologics, Hyderabad. QA Release date: 2026-01-28. "
            "Storage condition: 2–8°C, protected from light. Batch status: RELEASED — currently under "
            "cold-chain excursion investigation (DEV-2026-0412). Cold room assignment: CR-04, Hyderabad Hub."
        ),
        "translations": {
            "te": "BPR B-2291: ఇన్సులిన్ గ్లార్జిన్ పెన్ 300U/3mL. తయారీ: 2026-01-15. గడువు: 2027-01-14. 4,200 యూనిట్లు. 2–8°C నిల్వ. DEV-2026-0412 దర్యాప్తులో ఉంది.",
            "hi": "BPR B-2291: इंसुलिन ग्लार्गिन पेन 300U/3mL। निर्माण: 2026-01-15। समाप्ति: 2027-01-14। 4,200 इकाइयां। 2–8°C भंडारण। DEV-2026-0412 जांच के तहत।",
            "ta": "BPR B-2291: இன்சுலின் கிளார்கின் பென் 300U/3mL. உற்பத்தி: 2026-01-15. காலாவதி: 2027-01-14. 4,200 அலகுகள். 2–8°C சேமிப்பு. DEV-2026-0412 விசாரணையில் உள்ளது."
        }
    },

    # ════════════════════════════════════════════════════════════════════════════
    # FEVER TABLETS — Paracetamol · Ibuprofen · Aspirin · Combination Tablets
    # ════════════════════════════════════════════════════════════════════════════

    # ── Fever Tablet Storage SOP ──────────────────────────────────────────────
    {
        "id": "SOP-FVR-001 §2.1",
        "title": "Fever Tablet Storage & Handling SOP — Paracetamol, Ibuprofen, Aspirin",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-FVR-001 §2.1: Fever tablets storage requirements. "
            "Paracetamol (500 mg / 650 mg tabs): store below 25°C, away from moisture and direct sunlight. "
            "Do not refrigerate — moisture causes tablet softening and disintegration. "
            "Ibuprofen (200 mg / 400 mg tabs): store at 15–25°C, protect from light and humidity. "
            "Aspirin (75 mg / 300 mg tabs): store below 25°C in a cool dry place; "
            "aspirin is highly moisture-sensitive — exposure causes hydrolysis to acetic acid (vinegar smell = discard immediately). "
            "Combination fever tablets (Paracetamol + Caffeine, Paracetamol + Phenylephrine): store below 30°C, away from humidity. "
            "All fever tablets must be stored in original blister packaging until dispensing. "
            "Stock older than 6 months must have expiry rechecked before batch issue to warehouses. "
            "Cold-chain storage is NOT required for fever tablets — ambient warehouse storage is sufficient."
        ),
        "translations": {
            "te": "SOP-FVR-001 §2.1: పారాసెటమాల్ (500/650 mg): 25°C కంటే తక్కువ, తేమ మరియు సూర్యకాంతి నుండి దూరంగా నిల్వ చేయండి. రిఫ్రిజిరేటర్‌లో పెట్టకండి. ఇబుప్రోఫెన్ (200/400 mg): 15–25°C లో ఉంచండి. ఆస్పిరిన్ (75/300 mg): 25°C కంటే తక్కువ, పూర్తిగా పొడి చోట ఉంచండి — తేమ తగిలితే వెనిగర్ వాసన వస్తే వెంటనే వేయించండి. అన్ని జ్వర మాత్రలు అసలు బ్లిస్టర్ ప్యాకేజింగ్‌లోనే ఉంచాలి.",
            "hi": "SOP-FVR-001 §2.1: पेरासिटामोल (500/650 mg): 25°C से कम, नमी और धूप से दूर रखें। रेफ्रिजरेट न करें। इबुप्रोफेन (200/400 mg): 15–25°C पर रखें। एस्पिरिन (75/300 mg): 25°C से कम, पूरी तरह सूखी जगह रखें — नमी से सिरके की गंध आए तो तुरंत नष्ट करें। सभी बुखार की गोलियां मूल ब्लिस्टर पैकेजिंग में रखें।",
            "ta": "SOP-FVR-001 §2.1: பாரசிட்டமால் (500/650 mg): 25°C க்கும் குறைவாக, ஈரப்பதம் மற்றும் வெயிலில் இருந்து தள்ளி வைக்கவும். குளிர்சாதன பெட்டியில் வைக்கக்கூடாது. இபுப்ரோஃபென் (200/400 mg): 15–25°C இல் வைக்கவும். ஆஸ்பிரின் (75/300 mg): 25°C க்கும் குறைவாக வைக்கவும் — ஈரப்பதத்தால் வினிகர் வாசனை வந்தால் உடனடியாக அகற்றவும். அனைத்து காய்ச்சல் மாத்திரைகளையும் அசல் பிளிஸ்டர் பேக்கேஜிங்கில் வைக்கவும்."
        }
    },
    # ── Fever Tablet Dispensing & Dose SOP ───────────────────────────────────
    {
        "id": "SOP-FVR-DISP-002",
        "title": "Fever Tablet Dispensing, Dosing & Administration SOP",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-FVR-DISP-002: Fever tablet dispensing and dosing guidelines. "
            "Paracetamol (Crocin, Calpol, Dolo 650): Adults — 500–1000 mg every 4–6 hours; max 4g/day. "
            "Children — 10–15 mg/kg every 4–6 hours; pediatric suspension preferred under 5 years. "
            "Do NOT combine with other paracetamol-containing products (risk of hepatotoxicity). "
            "Ibuprofen (Brufen, Combiflam): Adults — 200–400 mg every 6–8 hours with food; max 1200 mg/day OTC. "
            "Contraindicated in: peptic ulcer, renal impairment, pregnancy (3rd trimester), children under 3 months. "
            "Aspirin (Dispirin, Ecosprin): Adults only — 300–600 mg every 4–6 hours for fever. "
            "NEVER give Aspirin to children under 16 years — risk of Reye's syndrome. "
            "Combination tablets (Sumo, Cheston Cold): verify active ingredients before co-prescribing to avoid duplication. "
            "All dispensing must be recorded with patient name, MRN, drug name, batch, dose, and date in the dispensing register."
        ),
        "translations": {
            "te": "SOP-FVR-DISP-002: పారాసెటమాల్ (Crocin/Dolo 650): పెద్దలు — 500–1000 mg ప్రతి 4–6 గంటలకు; రోజుకు గరిష్టం 4g. పిల్లలు — 10–15 mg/kg. ఇతర పారాసెటమాల్ ప్రొడక్ట్స్‌తో కలపకూడదు. ఇబుప్రోఫెన్ (Brufen): 200–400 mg భోజనంతో; పెప్టిక్ అల్సర్, మూత్రపిండ సమస్య ఉన్నవారికి నిషిద్ధం. ఆస్పిరిన్: 16 సంవత్సరాల లోపు పిల్లలకు ఇవ్వకూడదు — రేయెస్ సిండ్రోమ్ ప్రమాదం.",
            "hi": "SOP-FVR-DISP-002: पेरासिटामोल (Crocin/Dolo 650): वयस्क — 500–1000 mg हर 4–6 घंटे; अधिकतम 4g/दिन। बच्चे — 10–15 mg/kg। अन्य पेरासिटामोल उत्पादों के साथ न दें। इबुप्रोफेन (Brufen): 200–400 mg भोजन के साथ; पेप्टिक अल्सर, गुर्दे की समस्या में वर्जित। एस्पिरिन: 16 साल से कम बच्चों को कभी न दें — रेय सिंड्रोम का खतरा।",
            "ta": "SOP-FVR-DISP-002: பாரசிட்டமால் (Crocin/Dolo 650): பெரியவர்கள் — 500–1000 mg ஒவ்வொரு 4–6 மணி நேரமும்; அதிகபட்சம் 4g/நாள். குழந்தைகள் — 10–15 mg/kg. மற்ற பாரசிட்டமால் தயாரிப்புகளுடன் சேர்க்கக்கூடாது. இபுப்ரோஃபென் (Brufen): 200–400 mg உணவுடன்; அல்சர், சிறுநீரக பிரச்சனையில் தவிர்க்கவும். ஆஸ்பிரின்: 16 வயதுக்கு கீழ் குழந்தைகளுக்கு கொடுக்கவே கூடாது — ரேயே சிண்ட்ரோம் அபாயம்."
        }
    },
    # ── Fever Tablet Adverse Event SOP ───────────────────────────────────────
    {
        "id": "SOP-FVR-AE-003",
        "title": "Fever Tablet Adverse Event Reporting SOP — Hepatotoxicity, GI Bleed, Reye's",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-FVR-AE-003: Adverse events specific to fever tablets. "
            "Paracetamol overdose / hepatotoxicity: symptoms — nausea, vomiting, right upper quadrant pain, jaundice. "
            "Action: immediate N-acetylcysteine (NAC) infusion if >150 mg/kg ingested or within 24 hours of overdose; "
            "admit to hospital, monitor LFTs and INR. Report to CDSCO within 15 days as serious AE. "
            "Ibuprofen GI bleed: symptoms — haematemesis, melaena, hypotension. "
            "Action: stop ibuprofen, IV omeprazole, urgent GI review, IV fluids. "
            "Aspirin allergy / bronchospasm: symptoms — wheezing, urticaria within 30 minutes of dose. "
            "Action: stop aspirin, give antihistamine + salbutamol nebulisation, monitor SpO2. "
            "Reye's syndrome (Aspirin in children): fever, vomiting, confusion, liver enlargement — "
            "emergency admission, supportive care, avoid all NSAIDs. "
            "All serious fever tablet AEs must be reported to CDSCO within 15 days using Form AE-01."
        ),
        "translations": {
            "te": "SOP-FVR-AE-003: పారాసెటమాల్ ఓవర్‌డోజ్: వెంటనే N-acetylcysteine ఇన్ఫ్యూజన్ ఇవ్వండి; LFTs మరియు INR పర్యవేక్షించండి. 15 రోజుల్లో CDSCO కి నివేదించండి. ఇబుప్రోఫెన్ GI బ్లీడ్: IV ఒమేప్రజోల్ ఇవ్వండి. ఆస్పిరిన్ అలర్జీ: యాంటీహిస్టమైన్ + శాల్బుటమాల్. రేయెస్ సిండ్రోమ్: ఎమర్జెన్సీ అడ్మిషన్, NSAIDs నిలిపివేయండి.",
            "hi": "SOP-FVR-AE-003: पेरासिटामोल ओवरडोज़: तुरंत N-acetylcysteine इन्फ्यूजन; LFT और INR निगरानी। 15 दिनों में CDSCO को रिपोर्ट। इबुप्रोफेन GI ब्लीड: IV ओमेप्राज़ोल दें। एस्पिरिन एलर्जी: एंटीहिस्टामाइन + सल्बुटामोल। रेय सिंड्रोम: आपातकालीन भर्ती, सभी NSAIDs बंद।",
            "ta": "SOP-FVR-AE-003: பாரசிட்டமால் அதிகளவு: உடனடியாக N-acetylcysteine உட்செலுத்தல்; LFT மற்றும் INR கண்காணிப்பு. 15 நாட்களில் CDSCO க்கு தெரிவிக்கவும். இபுப்ரோஃபென் GI இரத்தப்போக்கு: IV ஒமிபிரசோல். ஆஸ்பிரின் அலர்ஜி: ஆன்டிஹிஸ்டமின் + சால்புட்டமால். ரேயே சிண்ட்ரோம்: அவசர அனுமதி, அனைத்து NSAIDகளும் நிறுத்தவும்."
        }
    },
    # ── Fever Tablet Stability & Expiry SOP ──────────────────────────────────
    {
        "id": "SOP-FVR-STB-004",
        "title": "Fever Tablet Stability, Expiry & Quality Check SOP",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-FVR-STB-004: Fever tablet stability, expiry, and in-process quality checks. "
            "Paracetamol tablets: shelf life typically 36–60 months from manufacture. "
            "Visual inspection: tablets must be white, uncoated or film-coated, uniform, no cracks or discolouration. "
            "Ibuprofen tablets: shelf life 24–36 months. Yellow-orange discolouration indicates oxidative degradation — quarantine immediately. "
            "Aspirin tablets: shelf life 24–36 months. Vinegar (acetic acid) odour confirms hydrolytic degradation — discard entire batch. "
            "Dolo 650 (Paracetamol 650 mg): popular brand; store at room temperature; "
            "re-check if stored >3 months in high-humidity regions (Kerala, Assam, coastal areas). "
            "Combiflam (Ibuprofen 400 mg + Paracetamol 325 mg): dual-API tablet — verify both APIs are within spec before batch release. "
            "Batch release requires CoA (Certificate of Analysis) with dissolution test, assay, and disintegration time results on file."
        ),
        "translations": {
            "te": "SOP-FVR-STB-004: పారాసెటమాల్ మాత్రలు: తయారీ నుండి 36–60 నెలలు. తెల్లగా, పగుళ్లు లేకుండా ఉండాలి. ఇబుప్రోఫెన్: 24–36 నెలలు; పసుపు-నారింజ రంగు వస్తే వెంటనే క్వారంటైన్. ఆస్పిరిన్: వెనిగర్ వాసన వస్తే మొత్తం బ్యాచ్ వేయించండి. Dolo 650: అధిక తేమ ఉన్న ప్రాంతాల్లో 3 నెలలకు ఒకసారి తనిఖీ చేయండి. Combiflam: రెండు APIs కూడా స్పెసిఫికేషన్ లో ఉన్నాయో ధృవీకరించండి.",
            "hi": "SOP-FVR-STB-004: पेरासिटामोल टैबलेट: निर्माण से 36–60 महीने। सफेद, बिना दरार। इबुप्रोफेन: 24–36 महीने; पीला-नारंगी रंग आने पर तुरंत क्वारंटीन। एस्पिरिन: सिरके की गंध आने पर पूरा बैच नष्ट करें। Dolo 650: उच्च-आर्द्रता क्षेत्रों में 3 महीने में जांचें। Combiflam: दोनों APIs स्पेसिफिकेशन में सत्यापित करें।",
            "ta": "SOP-FVR-STB-004: பாரசிட்டமால் மாத்திரைகள்: தயாரிப்பிலிருந்து 36–60 மாதங்கள். வெண்மையாக, வெடிப்பு இல்லாமல் இருக்க வேண்டும். இபுப்ரோஃபென்: 24–36 மாதங்கள்; மஞ்சள்-ஆரஞ்சு நிறம் வந்தால் உடனடியாக தனிமைப்படுத்தவும். ஆஸ்பிரின்: வினிகர் வாசனை வந்தால் முழு தொகுதியையும் அகற்றவும். Dolo 650: அதிக ஈரப்பதமுள்ள பகுதிகளில் 3 மாதத்திற்கு ஒரு முறை சரிபார்க்கவும். Combiflam: இரண்டு APIகளும் விவரக்குறிப்பில் உள்ளதை உறுதிப்படுத்தவும்."
        }
    },
    # ── Fever Tablet CAPA ─────────────────────────────────────────────────────
    {
        "id": "CAPA-FVR-2025-022",
        "title": "CAPA: Aspirin Batch Hydrolysis — Kolkata Distribution Hub",
        "type": "CAPA Ticket",
        "language": "EN",
        "source": "CAPA",
        "content": (
            "CAPA-FVR-2025-022: Batch Aspirin 300 mg (Batch ASP-7714, 50,000 tablets) stored at Kolkata "
            "distribution hub reported strong acetic acid (vinegar) odour on 2025-08-10, confirmed hydrolytic "
            "degradation due to storage in non-air-conditioned zone during monsoon (humidity 88%). "
            "Corrective action: immediate quarantine of entire batch ASP-7714; batch destroyed per SOP-WH-022 "
            "pharmaceutical waste disposal. Market recall not required (product not yet distributed). "
            "Preventive action: humidity monitoring (target <65% RH) with auto-alarm installed in all tablet "
            "storage bays; silica gel sachets added inside secondary packaging for aspirin. "
            "SOP-FVR-001 updated to specify humidity threshold. Status: CLOSED. Verified QA 2025-09-05."
        ),
        "translations": {
            "te": "CAPA-FVR-2025-022: కోల్‌కతా హబ్‌లో Aspirin బ్యాచ్ ASP-7714 (50,000 మాత్రలు) మాన్సూన్ సమయంలో 88% తేమలో హైడ్రాలిసిస్ అయింది — వెనిగర్ వాసన ధృవీకరించింది. మొత్తం బ్యాచ్ నాశనం చేశారు. హ్యుమిడిటీ అలారం మరియు సిలికా జెల్ సాచెట్స్ అమర్చారు. స్థితి: మూసివేయబడింది.",
            "hi": "CAPA-FVR-2025-022: कोलकाता हब में Aspirin बैच ASP-7714 (50,000 टैबलेट) मानसून में 88% नमी से हाइड्रोलिसिस हुई — सिरके की गंध से पुष्टि। पूरा बैच नष्ट। नमी अलार्म और सिलिका जेल सैशे लगाए। स्थिति: बंद।",
            "ta": "CAPA-FVR-2025-022: கொல்கத்தா மையத்தில் Aspirin தொகுதி ASP-7714 (50,000 மாத்திரைகள்) பருவமழை காலத்தில் 88% ஈரப்பதத்தில் நீராற்பகுப்பு ஆனது — வினிகர் வாசனையால் உறுதி. முழு தொகுதியும் அழிக்கப்பட்டது. ஈரப்பத அலார்ம் மற்றும் சிலிக்கா ஜெல் பொட்டலங்கள் நிறுவப்பட்டன. நிலை: மூடப்பட்டது."
        }
    },
    # ── Fever Tablet Batch Record ─────────────────────────────────────────────
    {
        "id": "BPR-DOLO650-B4421",
        "title": "Batch Production Record — Dolo 650 (Paracetamol 650 mg Tablets)",
        "type": "Batch Record",
        "language": "EN",
        "source": "Batch Records",
        "content": (
            "Batch Production Record DOLO650-B4421: Product: Paracetamol Tablets IP 650 mg (Dolo 650). "
            "Manufacturer: Micro Labs Ltd, Bangalore. Batch size: 500,000 tablets. "
            "Manufactured: 2026-03-01. Expiry: 2029-02-28. QA Release date: 2026-03-20. "
            "Storage condition: below 25°C, dry place, protect from moisture. "
            "CoA parameters: Assay 98.9% (spec 98.0–101.0%), Dissolution at 30 min: 94% (spec ≥80%), "
            "Disintegration time: 4 min (spec ≤15 min), Moisture: 0.3% (spec ≤0.5%). "
            "Batch status: RELEASED. Distributed to Hyderabad, Lucknow, Chennai, Delhi hubs. "
            "Special instruction: do not store near high-moisture areas; monitor quarterly in coastal warehouses."
        ),
        "translations": {
            "te": "BPR DOLO650-B4421: Paracetamol 650 mg (Dolo 650). Micro Labs Ltd, Bangalore. 500,000 మాత్రలు. తయారీ: 2026-03-01. గడువు: 2029-02-28. 25°C కంటే తక్కువ, పొడి చోట నిల్వ చేయండి. అస్సే 98.9%, డిజలోషన్ 94%, డిసిన్టిగ్రేషన్ 4 నిమిషాలు. స్థితి: విడుదలైంది.",
            "hi": "BPR DOLO650-B4421: Paracetamol 650 mg (Dolo 650)। Micro Labs Ltd, बैंगलोर। 500,000 टैबलेट। निर्माण: 2026-03-01। समाप्ति: 2029-02-28। 25°C से कम, सूखी जगह रखें। असे 98.9%, डिसोल्यूशन 94%, विघटन समय 4 मिनट। स्थिति: जारी।",
            "ta": "BPR DOLO650-B4421: Paracetamol 650 mg (Dolo 650). Micro Labs Ltd, பெங்களூர். 500,000 மாத்திரைகள். தயாரிப்பு: 2026-03-01. காலாவதி: 2029-02-28. 25°C க்கும் குறைவாக, வறண்ட இடத்தில் வைக்கவும். அஸ்ஸே 98.9%, கரைதல் 94%, சிதைவு நேரம் 4 நிமிடங்கள். நிலை: வெளியிடப்பட்டது."
        }
    },

    # ════════════════════════════════════════════════════════════════════════════
    # PIMPLES / ACNE — What to use · Where to apply · How to use · Locations
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "SOP-DERM-001",
        "title": "Pimple & Acne Treatment SOP — Topical & Oral Medications",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-DERM-001: Pimple and Acne treatment guidelines. "
            "WHAT TO USE: "
            "Mild acne (blackheads, whiteheads): Benzoyl Peroxide 2.5–5% gel (Benzac, Persol) OR Salicylic Acid 2% face wash (Clean & Clear, Acne-Aid). "
            "Moderate acne (papules, pustules): Clindamycin 1% gel (Clindac-A) applied topically + Adapalene 0.1% gel (Deriva, Adaferin) at night. "
            "Severe or cystic acne: Isotretinoin 10–20 mg oral tablet (Isotroin, Acutane) — requires dermatologist prescription; mandatory pregnancy test before use. "
            "WHERE TO APPLY: Face (forehead, nose, chin — T-zone), cheeks, back, chest, shoulders. "
            "Do NOT apply inside eyes, nostrils, lips, or on broken skin. "
            "HOW TO USE: "
            "1. Wash affected area with mild cleanser, pat dry. "
            "2. Apply a pea-sized amount of gel/cream to affected spots only — do not spread over entire face initially. "
            "3. Benzoyl Peroxide: apply once daily at night; causes bleaching — avoid white fabrics. "
            "4. Adapalene/Retinoids: apply only at night; avoid sun exposure — use SPF 30+ sunscreen in the morning. "
            "5. Clindamycin gel: apply twice daily (morning and night) after washing. "
            "6. Oral Isotretinoin: once daily with fatty meal; take for 4–6 months full course. "
            "LOCATIONS (Cipharma hub stock): Hyderabad, Mumbai, Delhi, Chennai, Bangalore hubs stock dermatology range. "
            "Do not store Adapalene/Isotretinoin above 25°C or in direct sunlight — heat causes retinoid degradation."
        ),
        "translations": {
            "te": "SOP-DERM-001: మొటిమలు మరియు పింపిల్స్ చికిత్స. ఏమి వాడాలి: తేలికపాటి మొటిమలకు Benzoyl Peroxide 2.5–5% జెల్ లేదా Salicylic Acid 2% ఫేస్ వాష్. మధ్యస్థ మొటిమలకు Clindamycin 1% జెల్ + Adapalene 0.1% రాత్రి. తీవ్రమైనవారికి Isotretinoin నోటి మాత్ర (డాక్టర్ ప్రిస్క్రిప్షన్ తప్పనిసరి). ఎక్కడ వాడాలి: ముఖం (T-జోన్), వీపు, ఛాతీ. కళ్ళు, పెదవుల దగ్గర వాడకండి. ఎలా వాడాలి: శుభ్రం చేసి, ఆరిన తర్వాత చిన్న పరిమాణంలో రాత్రి వాడండి. Adapalene రాత్రి మాత్రమే — SPF 30+ పగలు వాడండి.",
            "hi": "SOP-DERM-001: पिंपल्स और मुंहासे उपचार। क्या उपयोग करें: हल्के मुंहासों के लिए Benzoyl Peroxide 2.5–5% जेल या Salicylic Acid 2% फेस वॉश। मध्यम मुंहासों के लिए Clindamycin 1% जेल + Adapalene 0.1% रात को। गंभीर के लिए Isotretinoin मौखिक (डॉक्टर पर्चा जरूरी)। कहाँ लगाएं: चेहरा (T-ज़ोन), पीठ, छाती। आँखें, होंठ के पास न लगाएं। कैसे उपयोग करें: साफ कर, सुखाकर, रात में मटर के दाने जितना लगाएं। Adapalene केवल रात को — दिन में SPF 30+ लगाएं।",
            "ta": "SOP-DERM-001: பருக்கள் மற்றும் முகப்பரு சிகிச்சை. என்ன பயன்படுத்தவும்: லேசான பருக்களுக்கு Benzoyl Peroxide 2.5–5% ஜெல் அல்லது Salicylic Acid 2% ஃபேஸ் வாஷ். மிதமான பருக்களுக்கு Clindamycin 1% ஜெல் + Adapalene 0.1% இரவில். தீவிரமானதற்கு Isotretinoin வாய்வழி மாத்திரை (மருத்துவர் பரிந்துரை கட்டாயம்). எங்கு பயன்படுத்தவும்: முகம் (T-ஜோன்), முதுகு, மார்பு. கண்கள், உதடுகளுக்கு அருகில் வேண்டாம். எப்படி பயன்படுத்தவும்: சுத்தம் செய்து, காய வைத்து, இரவில் பட்டாணி அளவு தடவுங்கள். Adapalene இரவில் மட்டும் — பகலில் SPF 30+ பயன்படுத்தவும்."
        }
    },
    {
        "id": "SOP-DERM-AE-002",
        "title": "Acne Medication Adverse Event SOP — Retinoid Toxicity & Skin Reactions",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-DERM-AE-002: Adverse events from acne medications. "
            "Benzoyl Peroxide: skin dryness, peeling, mild burning — reduce frequency to every other night. "
            "Contact allergy (redness, swelling, hives) — stop immediately, apply hydrocortisone 1% cream. "
            "Clindamycin topical: rare pseudomembranous colitis (diarrhoea, abdominal cramps) if absorbed — stop, GI review. "
            "Adapalene/Retinoids: retinoid dermatitis (severe dryness, peeling, photosensitivity) — reduce to 2–3 times per week, "
            "use heavy moisturiser, avoid AHAs and BHAs simultaneously. "
            "Isotretinoin (oral) — HIGH RISK: "
            "Teratogenicity (causes severe birth defects) — mandatory contraception for all females of childbearing age; "
            "pregnancy test before each monthly prescription. "
            "Liver toxicity — LFT monitoring every 4–6 weeks. "
            "Elevated triglycerides — fasting lipid profile every 8 weeks. "
            "Psychiatric effects (depression, suicidal ideation) — screen at every visit. "
            "Report all serious Isotretinoin AEs to CDSCO within 15 days using Form AE-01."
        ),
        "translations": {
            "te": "SOP-DERM-AE-002: మొటిమల మందుల దుష్ప్రభావాలు. Benzoyl Peroxide: చర్మం పొడిగా అవుతుంది — ప్రతి రెండు రాత్రులకు ఒకసారి వాడండి. Isotretinoin (నోటి మాత్ర): అత్యంత ప్రమాదకరం — పుట్టబోయే శిశువులలో తీవ్రమైన లోపాలు కలిగిస్తుంది. మహిళలకు గర్భనిరోధకం తప్పనిసరి. ప్రతి 4–6 వారాలకు LFT పరీక్ష. మాంద్యం లక్షణాలు వస్తే వెంటనే వైద్యుడిని సంప్రదించండి.",
            "hi": "SOP-DERM-AE-002: मुंहासे दवाओं के दुष्प्रभाव। Benzoyl Peroxide: त्वचा सूखापन — हर दूसरी रात उपयोग करें। Isotretinoin (मौखिक): अत्यधिक जोखिम — जन्म दोष का कारण। महिलाओं के लिए गर्भनिरोधक अनिवार्य। हर 4–6 सप्ताह LFT जांच। अवसाद के लक्षण आने पर तुरंत डॉक्टर से मिलें।",
            "ta": "SOP-DERM-AE-002: முகப்பரு மருந்துகளின் பக்க விளைவுகள். Benzoyl Peroxide: தோல் வறட்சி — ஒவ்வொரு இரண்டு இரவுக்கும் ஒரு முறை பயன்படுத்தவும். Isotretinoin (வாய்வழி): மிக அதிக ஆபத்து — பிறப்பு குறைபாடுகள் ஏற்படும். பெண்களுக்கு கருத்தடை கட்டாயம். ஒவ்வொரு 4–6 வாரமும் LFT பரிசோதனை. மனச்சோர்வு அறிகுறிகள் வந்தால் உடனடியாக மருத்துவரை சந்திக்கவும்."
        }
    },
    {
        "id": "CAPA-DERM-2026-004",
        "title": "CAPA: Isotretinoin Dispensed Without Pregnancy Test — Pune",
        "type": "CAPA Ticket",
        "language": "EN",
        "source": "CAPA",
        "content": (
            "CAPA-DERM-2026-004: Near-miss incident on 2026-02-18, Pune retail pharmacy partner. "
            "Isotretinoin 20 mg (Batch ISO-3312) dispensed to a female patient of childbearing age "
            "without mandatory urine pregnancy test confirmation or contraception counselling. "
            "Detected during pharmacovigilance review. No pregnancy confirmed — no patient harm reported. "
            "Root cause: pharmacist did not follow iPLEDGE-equivalent Isotretinoin dispensing checklist. "
            "Corrective action: immediate retraining of all dispensing pharmacists on Isotretinoin REMS protocol. "
            "Preventive action: mandatory electronic checklist in dispensing software before Isotretinoin can be billed. "
            "Status: OPEN — software update due 2026-03-15. CDSCO notified."
        ),
        "translations": {
            "te": "CAPA-DERM-2026-004: Pune లో Isotretinoin గర్భ పరీక్ష లేకుండా ఇవ్వబడింది. నేరుగా నష్టం లేదు. ఫార్మసిస్ట్‌లకు తక్షణ పున:శిక్షణ. డిస్పెన్సింగ్ సాఫ్ట్‌వేర్‌లో తప్పనిసరి చెక్‌లిస్ట్. స్థితి: ఓపెన్.",
            "hi": "CAPA-DERM-2026-004: पुणे में Isotretinoin गर्भावस्था परीक्षण के बिना दी गई। कोई नुकसान नहीं। फार्मासिस्टों को तत्काल पुनः प्रशिक्षण। डिस्पेंसिंग सॉफ्टवेयर में अनिवार्य चेकलिस्ट। स्थिति: खुला।",
            "ta": "CAPA-DERM-2026-004: புனேவில் Isotretinoin கர்ப்பப் பரிசோதனை இல்லாமல் வழங்கப்பட்டது. பாதிப்பு இல்லை. மருந்தாளர்களுக்கு உடனடி மறுபயிற்சி. மருந்து மென்பொருளில் கட்டாய சரிபார்ப்பு பட்டியல். நிலை: திறந்தது."
        }
    },

    # ════════════════════════════════════════════════════════════════════════════
    # LEG PAIN — What to use · Where to apply · How to use · Locations
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "SOP-PAIN-LEG-001",
        "title": "Leg Pain Treatment SOP — Muscle Pain, Joint Pain, Cramps, Neuropathy",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-PAIN-LEG-001: Leg pain treatment guidelines covering muscle pain, joint pain, cramps, and neuropathy. "
            "WHAT TO USE: "
            "Muscle cramps / spasm: Cyclobenzaprine 5–10 mg (muscle relaxant) OR Magnesium supplement 300–400 mg daily. "
            "Inflammatory joint / knee pain: Diclofenac Sodium 50 mg tablet twice daily with food (Voveran, Voltaren) "
            "OR Diclofenac 1% gel applied topically (Voveran Emulgel, Omnigel). "
            "General muscle soreness / ache: Ibuprofen 400 mg tablet every 6–8 hours OR Combiflam (Ibuprofen+Paracetamol). "
            "Leg neuropathy / nerve pain (diabetes-related): Pregabalin 75 mg (Lyrica) OR Gabapentin 300 mg — requires prescription. "
            "Deep Vein Thrombosis (DVT) leg pain — EMERGENCY: swelling + redness + warmth in one leg — "
            "do NOT apply heat or massage; refer to hospital immediately for Doppler ultrasound. "
            "WHERE TO APPLY (topical): Apply gel/cream directly to the painful muscle or joint. "
            "Common sites: calf muscle, shin, knee joint, thigh (front and back), ankle. "
            "Do NOT apply over open wounds, broken skin, or infected areas. "
            "HOW TO USE: "
            "Oral tablets: take with food; do not crush enteric-coated tablets. "
            "Topical gel (Diclofenac/Omnigel): apply 2–4 cm strip, massage gently in circular motion until absorbed; wash hands after. Apply 3–4 times daily. "
            "RICE protocol for acute injury: Rest, Ice (20 min every 2h), Compression (elastic bandage), Elevation (raise leg above heart level). "
            "LOCATIONS: All Cipharma hubs (Hyderabad, Lucknow, Mumbai, Chennai, Delhi, Bangalore) stock Diclofenac and Ibuprofen. "
            "Pregabalin / Gabapentin: Schedule H drug — available only at licensed pharmacy with valid prescription."
        ),
        "translations": {
            "te": "SOP-PAIN-LEG-001: కాలు నొప్పి చికిత్స. ఏమి వాడాలి: కండర నొప్పికి Ibuprofen 400 mg మాత్ర లేదా Diclofenac జెల్. మోకాలు నొప్పికి Diclofenac 50 mg మాత్ర. నరాల నొప్పికి Pregabalin 75 mg (డాక్టర్ ప్రిస్క్రిప్షన్ అవసరం). DVT శంక ఉంటే వెంటనే ఆసుపత్రికి వెళ్ళండి. ఎక్కడ వాడాలి: పిక్క కండర, మోకాలు, తొడ, చీల మండ. ఎలా వాడాలి: జెల్‌ను సర్కిల్‌లో మసాజ్ చేయండి; రోజుకు 3–4 సార్లు. RICE పద్ధతి: విశ్రాంతి, మంచు, కట్టు, పైకెత్తడం.",
            "hi": "SOP-PAIN-LEG-001: पैर दर्द उपचार। क्या उपयोग करें: मांसपेशी दर्द के लिए Ibuprofen 400 mg गोली या Diclofenac जेल। घुटने दर्द के लिए Diclofenac 50 mg गोली। नसों के दर्द के लिए Pregabalin 75 mg (डॉक्टर पर्चा जरूरी)। DVT संदेह पर तुरंत अस्पताल जाएं। कहाँ लगाएं: पिंडली, घुटना, जांघ, टखना। कैसे उपयोग करें: जेल को गोलाकार मालिश करें; दिन में 3–4 बार। RICE तरीका: आराम, बर्फ, पट्टी, ऊंचाई।",
            "ta": "SOP-PAIN-LEG-001: கால் வலி சிகிச்சை. என்ன பயன்படுத்தவும்: தசை வலிக்கு Ibuprofen 400 mg மாத்திரை அல்லது Diclofenac ஜெல். முழங்கால் வலிக்கு Diclofenac 50 mg மாத்திரை. நரம்பு வலிக்கு Pregabalin 75 mg (மருத்துவர் பரிந்துரை தேவை). DVT சந்தேகம் இருந்தால் உடனடியாக மருத்துவமனைக்கு செல்லவும். எங்கு தடவுவது: கால் தசை, முழங்கால், தொடை, கணுக்கால். எப்படி: ஜெல்லை வட்டமாக மசாஜ் செய்யுங்கள்; நாளுக்கு 3–4 முறை. RICE முறை: ஓய்வு, பனிக்கட்டி, கட்டு, உயரம்."
        }
    },
    {
        "id": "CAPA-PAIN-LEG-2025-019",
        "title": "CAPA: DVT Missed — Patient Treated for 'Leg Cramp' at Field Site",
        "type": "CAPA Ticket",
        "language": "EN",
        "source": "CAPA",
        "content": (
            "CAPA-PAIN-LEG-2025-019: Adverse event on 2025-07-22. Field health worker at Bhiwandi warehouse "
            "treated a worker's calf swelling with Diclofenac gel and hot compress for 3 days, assuming muscle cramp. "
            "Worker later presented to hospital with confirmed DVT (popliteal vein thrombosis). "
            "Hot compress and massage of a DVT can dislodge clot and cause pulmonary embolism — HIGH RISK. "
            "Root cause: field health worker lacked DVT recognition training (swelling + redness + warmth = DVT red flag). "
            "Corrective action: immediate DVT awareness training for all 48 field health workers in Maharashtra zone. "
            "Preventive action: DVT red-flag poster displayed at all warehouse first-aid stations. "
            "SOP-PAIN-LEG-001 updated with DVT emergency protocol. Status: CLOSED. QA verified 2025-08-10."
        ),
        "translations": {
            "te": "CAPA-PAIN-LEG-2025-019: Bhiwandi లో DVT ని కండర నొప్పిగా పొరబడ్డారు. వేడి కంప్రెస్ మరియు మసాజ్ అప్లై చేశారు — ప్రమాదకరం. DVT లక్షణాలు: ఒక కాలులో వాపు + ఎరుపు + వేడి = వెంటనే ఆసుపత్రి. 48 ఆరోగ్య కార్మికులకు శిక్షణ. DVT పోస్టర్లు అన్ని ఫస్ట్-ఎయిడ్ స్టేషన్లలో. స్థితి: మూసివేయబడింది.",
            "hi": "CAPA-PAIN-LEG-2025-019: भिवंडी में DVT को मांसपेशी ऐंठन समझा गया। गर्म सेक और मालिश की गई — खतरनाक। DVT लक्षण: एक पैर में सूजन + लालिमा + गर्मी = तुरंत अस्पताल। 48 स्वास्थ्य कर्मियों को प्रशिक्षण। DVT पोस्टर सभी प्राथमिक चिकित्सा केंद्रों पर। स्थिति: बंद।",
            "ta": "CAPA-PAIN-LEG-2025-019: பிவாண்டியில் DVT ஐ தசை பிடிப்பாக தவறாக புரிந்துகொண்டனர். சூடான ஒத்தடம் மற்றும் மசாஜ் செய்தனர் — ஆபத்தானது. DVT அறிகுறிகள்: ஒரு காலில் வீக்கம் + சிவப்பு + வெப்பம் = உடனடியாக மருத்துவமனை. 48 சுகாதார தொழிலாளர்களுக்கு பயிற்சி. DVT சுவரொட்டிகள் அனைத்து முதலுதவி நிலையங்களிலும். நிலை: மூடப்பட்டது."
        }
    },

    # ════════════════════════════════════════════════════════════════════════════
    # BODY PAIN — What to use · Where to apply · How to use · Locations
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "SOP-PAIN-BODY-001",
        "title": "Body Pain Treatment SOP — Muscle Ache, Back Pain, Joint Pain, Post-Exertion",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-PAIN-BODY-001: Body pain treatment guidelines — covers muscle ache, back pain, joint pain, and post-exertion soreness. "
            "WHAT TO USE: "
            "Mild generalised body ache (fever-related, viral): Paracetamol 500–650 mg every 4–6 hours (Dolo 650, Crocin). "
            "Moderate muscle / back pain: Ibuprofen 400 mg every 6–8 hours with food OR Diclofenac 50 mg twice daily. "
            "Severe back / musculoskeletal pain: Aceclofenac 100 mg + Paracetamol 325 mg combination (Zerodol-P, Hifenac-P). "
            "Topical options: Diclofenac diethylamine 1.16% gel (Voveran Emulgel) OR Methyl Salicylate + Menthol cream (Moov, Volini) — apply to back, shoulder, neck, waist. "
            "Spray options: Volini spray, Omnigel spray — for quick application on back without bending. "
            "WHERE TO APPLY: "
            "Back pain: lumbar (lower back), thoracic (mid-back), cervical (neck-shoulder). "
            "Joint pain: shoulder, elbow, wrist, hip, knee, ankle. "
            "Do NOT apply over spine directly, face, genitals, or broken skin. "
            "HOW TO USE: "
            "Oral tablet: take with food to prevent gastric irritation. Do not lie down for 30 min after taking. "
            "Gel: apply 3–4 cm strip on the painful area; rub gently for 1–2 min; cover lightly with cloth (improves absorption). "
            "Spray: hold can 10–15 cm from skin, spray 2–3 seconds; do NOT spray near eyes or on face. "
            "Heat patch (Moov heat patch): peel and apply directly to skin; lasts 8–10 hours; do not use with topical gel simultaneously. "
            "LOCATIONS: Diclofenac gel and Moov/Volini stocked at all 6 Cipharma hubs: "
            "Hyderabad (HYD), Lucknow (LKO), Mumbai (BOM), Chennai (MAA), Delhi (DEL), Bangalore (BLR). "
            "Aceclofenac combinations: HYD, BOM, DEL hubs only. Reorder alert at <500 units stock."
        ),
        "translations": {
            "te": "SOP-PAIN-BODY-001: శరీర నొప్పి చికిత్స. ఏమి వాడాలి: తేలికపాటి నొప్పికి Paracetamol 650 mg. మధ్యస్థ నొప్పికి Ibuprofen 400 mg లేదా Diclofenac 50 mg భోజనంతో. తీవ్రమైన వెన్ను నొప్పికి Aceclofenac+Paracetamol కాంబినేషన్ (Zerodol-P). టాపికల్: Voveran Emulgel లేదా Moov/Volini క్రీమ్. స్ప్రే: Volini spray వెన్నుకు వంగకుండా వాడవచ్చు. ఎక్కడ వాడాలి: నడుము, భుజాలు, మోకాళ్ళు, మణికట్టు. ఎలా వాడాలి: జెల్ 3–4 cm పరిమాణంలో రాసి 1–2 నిమిషాలు మసాజ్ చేయండి. అన్ని 6 హబ్బులలో నిల్వ ఉంది.",
            "hi": "SOP-PAIN-BODY-001: शरीर दर्द उपचार। क्या उपयोग करें: हल्के दर्द के लिए Paracetamol 650 mg। मध्यम दर्द के लिए Ibuprofen 400 mg या Diclofenac 50 mg भोजन के साथ। गंभीर कमर दर्द के लिए Aceclofenac+Paracetamol (Zerodol-P)। टॉपिकल: Voveran Emulgel या Moov/Volini क्रीम। स्प्रे: Volini स्प्रे — बिना झुके पीठ पर लगाएं। कहाँ लगाएं: कमर, कंधे, घुटने, कलाई। कैसे उपयोग करें: जेल 3–4 cm लगाकर 1–2 मिनट मालिश करें। सभी 6 हब में उपलब्ध।",
            "ta": "SOP-PAIN-BODY-001: உடல் வலி சிகிச்சை. என்ன பயன்படுத்தவும்: லேசான வலிக்கு Paracetamol 650 mg. மிதமான வலிக்கு Ibuprofen 400 mg அல்லது Diclofenac 50 mg உணவுடன். தீவிர முதுகு வலிக்கு Aceclofenac+Paracetamol (Zerodol-P). தோல் மருந்து: Voveran Emulgel அல்லது Moov/Volini கிரீம். ஸ்ப்ரே: Volini spray — குனியாமல் முதுகில் பயன்படுத்தலாம். எங்கு தடவுவது: இடுப்பு, தோள்கள், முழங்கால், மணிக்கட்டு. எப்படி: ஜெல் 3–4 cm தடவி 1–2 நிமிடம் மசாஜ் செய்யுங்கள். அனைத்து 6 மையங்களிலும் கையிருப்பு உள்ளது."
        }
    },

    # ════════════════════════════════════════════════════════════════════════════
    # HEART PAIN (CHEST PAIN) — What to use · Where · How · Locations · EMERGENCY
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "SOP-CARD-001",
        "title": "Chest Pain / Heart Pain Emergency SOP — Angina, Heart Attack, GERD-related",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-CARD-001: Chest pain and heart pain — CRITICAL emergency protocol. "
            "STEP 1 — TRIAGE IMMEDIATELY: "
            "Cardiac chest pain (heart attack warning signs): central chest pressure/tightness, radiates to left arm/jaw/neck, "
            "sweating, nausea, breathlessness, feeling of doom — CALL 108 (ambulance) IMMEDIATELY. Do NOT drive to hospital. "
            "Angina (stable): chest tightness on exertion, relieved in 5 min with rest or GTN spray. "
            "WHAT TO USE: "
            "Suspected heart attack (STEMI/NSTEMI): "
            "1. Aspirin 300 mg — chew (do NOT swallow whole) immediately if no allergy. "
            "2. Glyceryl Trinitrate (GTN) spray 0.4 mg — 1 spray under the tongue; repeat every 5 min up to 3 doses if no relief. "
            "3. Do NOT give GTN if systolic BP <90 mmHg or patient has taken sildenafil (Viagra) in last 24 hours. "
            "Stable Angina (prescribed): GTN spray 0.4 mg sublingual before exertion OR Isosorbide Mononitrate 10–20 mg daily. "
            "Non-cardiac chest pain (GERD/acidity): Pantoprazole 40 mg or Omeprazole 20 mg before meals; "
            "Antacids (Gelusil, Digene) for immediate relief. "
            "WHERE TO USE / APPLY: "
            "GTN spray: under the tongue (sublingual) — NEVER swallow or inhale. Sit or lie down before using (causes sudden BP drop). "
            "Aspirin: chew and swallow with minimal water. "
            "Antacids: swallow liquid/tablet. "
            "HOW TO USE GTN SPRAY STEP-BY-STEP: "
            "1. Sit or lie down. 2. Remove cap, hold bottle upright. 3. Open mouth, lift tongue. "
            "4. Spray once under tongue. 5. Close mouth, do NOT swallow for 30 seconds. "
            "6. If no relief in 5 min — repeat, max 3 sprays. 7. If no relief after 3 sprays — CALL 108. "
            "LOCATIONS: GTN spray and Aspirin 300 mg emergency stock maintained at all 6 Cipharma hubs AND all warehouse first-aid kits. "
            "GTN spray: store upright at 15–25°C, away from heat and flame — FLAMMABLE propellant. "
            "Replace GTN spray every 12 months regardless of use — sublingual nitrates degrade quickly once opened. "
            "IMPORTANT: Chest pain is a MEDICAL EMERGENCY — always call 108 first. Medications are bridge support only."
        ),
        "translations": {
            "te": "SOP-CARD-001: గుండె / ఛాతీ నొప్పి అత్యవసర ప్రోటోకాల్. వెంటనే ట్రయాజ్ చేయండి: మధ్య ఛాతీ ఒత్తిడి, ఎడమ చేయికి వ్యాపించడం, చెమట, శ్వాస తీసుకోవడంలో ఇబ్బంది — వెంటనే 108 కి కాల్ చేయండి. ఏమి వాడాలి: అనుమానాస్పద హార్ట్ అటాక్: 1. Aspirin 300 mg నమిలి మింగండి. 2. GTN స్ప్రే 0.4 mg నాలుక కింద — 5 నిమిషాలకు ఒకసారి, గరిష్టం 3 సార్లు. BP <90 ఉంటే GTN ఇవ్వకండి. GERD నొప్పికి: Pantoprazole 40 mg భోజనం ముందు. ఎక్కడ: GTN స్ప్రే నాలుక కిందకు, మింగకండి. అన్ని 6 హబ్బులలో మరియు ఫస్ట్-ఎయిడ్ కిట్లలో అందుబాటులో ఉంది. GTN 15–25°C లో నేరుగా నిల్వ చేయండి — మండే పదార్థం.",
            "hi": "SOP-CARD-001: छाती/हृदय दर्द आपातकालीन प्रोटोकॉल। तुरंत ट्राइएज: केंद्रीय छाती दबाव, बाएं हाथ में फैलना, पसीना, सांस की तकलीफ — तुरंत 108 पर कॉल करें। क्या उपयोग करें: संदिग्ध हार्ट अटैक: 1. Aspirin 300 mg चबाएं। 2. GTN स्प्रे 0.4 mg जीभ के नीचे — 5 मिनट में एक बार, अधिकतम 3 बार। BP <90 पर GTN न दें। GERD के लिए: Pantoprazole 40 mg भोजन से पहले। कहाँ: GTN स्प्रे जीभ के नीचे, निगलें नहीं। सभी 6 हब और फर्स्ट-एड किट में उपलब्ध। GTN 15–25°C पर सीधा रखें — ज्वलनशील।",
            "ta": "SOP-CARD-001: நெஞ்சு/இதய வலி அவசர நெறிமுறை. உடனடி மதிப்பீடு: மத்திய நெஞ்சு அழுத்தம், இடது கை வரை பரவுதல், வியர்வை, சுவாசிக்க சிரமம் — உடனடியாக 108 அழைக்கவும். என்ன பயன்படுத்தவும்: சந்தேக மாரடைப்பு: 1. Aspirin 300 mg மென்று விழுங்கவும். 2. GTN ஸ்ப்ரே 0.4 mg நாக்கின் கீழ் — 5 நிமிடத்திற்கு ஒரு முறை, அதிகபட்சம் 3 முறை. BP <90 இருந்தால் GTN கொடுக்கக்கூடாது. GERD க்கு: Pantoprazole 40 mg உணவுக்கு முன். எங்கு: GTN ஸ்ப்ரே நாக்கின் கீழ், விழுங்கக்கூடாது. அனைத்து 6 மையங்கள் மற்றும் முதலுதவி கிட்டில் கிடைக்கும். GTN 15–25°C இல் நேரே வைக்கவும் — தீப்பிடிக்கும் பொருள்."
        }
    },
    {
        "id": "SOP-CARD-AE-002",
        "title": "Cardiac Medication Adverse Event SOP — GTN, Aspirin, Anticoagulants",
        "type": "Standard Operating Procedure",
        "language": "EN",
        "source": "QMS",
        "content": (
            "SOP-CARD-AE-002: Adverse events from cardiac and chest pain medications. "
            "GTN Spray: severe headache (most common — nitrate headache), hypotension, dizziness, flushing. "
            "Action: lay patient flat, raise legs, monitor BP; hypotension usually resolves in 5–10 min. "
            "Do NOT re-administer GTN if BP <90 systolic. "
            "Aspirin: GI bleeding (black stools, haematemesis) — stop Aspirin, IV omeprazole, urgent GI review. "
            "Aspirin allergy / NSAID-sensitive asthma: bronchospasm — stop, give salbutamol nebulisation. "
            "Long-term anticoagulants (Warfarin, Rivaroxaban for AF): bleeding risk — any unexplained bruising, "
            "blood in urine/stool, prolonged bleeding from cuts — urgent coagulation profile; "
            "Warfarin overdose: Vitamin K1 (Phytomenadione) 5–10 mg oral or IV. "
            "Statins (Atorvastatin, Rosuvastatin — for cardiac patients): "
            "myopathy (muscle pain, weakness, dark urine) — stop statin, check CK levels; rhabdomyolysis if severe. "
            "All serious cardiac medication AEs must be reported to CDSCO within 15 days."
        ),
        "translations": {
            "te": "SOP-CARD-AE-002: గుండె మందుల దుష్ప్రభావాలు. GTN స్ప్రే: తీవ్రమైన తలనొప్పి, రక్తపోటు తగ్గడం — రోగిని పడుకోబెట్టి కాళ్ళు పైకి ఎత్తండి. BP <90 ఉంటే GTN ఆపండి. ఆస్పిరిన్: GI బ్లీడింగ్ (నల్ల మలం) — వెంటనే ఆపి IV ఒమేప్రజోల్. స్టాటిన్లు (Atorvastatin): కండర నొప్పి, బలహీనత, చీకటి మూత్రం — ఆపి CK లెవెల్ పరీక్ష. అన్ని తీవ్రమైన AEలను 15 రోజుల్లో CDSCO కి నివేదించండి.",
            "hi": "SOP-CARD-AE-002: हृदय दवाओं के दुष्प्रभाव। GTN स्प्रे: तीव्र सिरदर्द, रक्तचाप गिरना — मरीज़ को लिटाएं, पैर ऊपर करें। BP <90 पर GTN बंद करें। एस्पिरिन: GI रक्तस्राव (काला मल) — तुरंत बंद करें, IV ओमेप्राज़ोल। स्टेटिन (Atorvastatin): मांसपेशी दर्द, कमजोरी, गहरा मूत्र — बंद करें, CK जांच। सभी गंभीर AE 15 दिनों में CDSCO को रिपोर्ट करें।",
            "ta": "SOP-CARD-AE-002: இதய மருந்துகளின் பக்க விளைவுகள். GTN ஸ்ப்ரே: தீவிர தலைவலி, இரத்த அழுத்தம் குறைவு — நோயாளியை படுக்கவை, கால்களை உயர்த்தவும். BP <90 ஆனால் GTN நிறுத்தவும். ஆஸ்பிரின்: GI இரத்தப்போக்கு (கருப்பு மலம்) — உடனடியாக நிறுத்தி IV ஒமிபிரசோல். ஸ்டேடின் (Atorvastatin): தசை வலி, பலவீனம், கருமை சிறுநீர் — நிறுத்தி CK சோதனை. அனைத்து தீவிர AEகளையும் 15 நாட்களில் CDSCOவிற்கு தெரிவிக்கவும்."
        }
    },
    {
        "id": "CAPA-CARD-2026-009",
        "title": "CAPA: GTN Spray Given to Hypotensive Patient — Lucknow Hub First Aid",
        "type": "CAPA Ticket",
        "language": "EN",
        "source": "CAPA",
        "content": (
            "CAPA-CARD-2026-009: Adverse event on 2026-01-14 at Lucknow hub first-aid station. "
            "Warehouse worker reported chest pain. First-aid responder administered GTN 0.4 mg spray. "
            "Patient's systolic BP was 82 mmHg (not checked before GTN administration). "
            "GTN caused severe hypotension — patient lost consciousness briefly. Recovered with IV fluids. "
            "GTN is CONTRAINDICATED when systolic BP <90 mmHg. "
            "Root cause: first-aid SOP did not include mandatory BP check before GTN. "
            "Corrective action: all first-aid responders retrained. SOP-CARD-001 updated — "
            "'CHECK BP BEFORE GTN' step made step #1 in bold. "
            "Preventive action: BP monitor added to all 6 hub first-aid kits; GTN pack labelled 'CHECK BP FIRST'. "
            "Status: CLOSED. QA verified 2026-02-01."
        ),
        "translations": {
            "te": "CAPA-CARD-2026-009: Lucknow హబ్‌లో BP చెక్ చేయకుండా GTN స్ప్రే ఇచ్చారు. BP 82 mmHg ఉంది. రోగి స్పృహ తప్పాడు — IV ద్రవాలతో కోలుకున్నారు. GTN: systolic BP <90 ఉంటే ఇవ్వకూడదు. అన్ని 6 హబ్ ఫస్ట్-ఎయిడ్ కిట్లకు BP మానిటర్ జోడించారు. స్థితి: మూసివేయబడింది.",
            "hi": "CAPA-CARD-2026-009: लखनऊ हब में BP जांचे बिना GTN स्प्रे दिया। BP 82 mmHg था। मरीज़ बेहोश हुआ — IV तरल से ठीक हुआ। GTN: systolic BP <90 पर न दें। सभी 6 हब फर्स्ट-एड किट में BP मॉनिटर जोड़ा। स्थिति: बंद।",
            "ta": "CAPA-CARD-2026-009: லக்னோ மையத்தில் BP பரிசோதிக்காமல் GTN ஸ்ப்ரே கொடுக்கப்பட்டது. BP 82 mmHg இருந்தது. நோயாளி சுயநினைவு இழந்தார் — IV திரவத்தால் மீட்கப்பட்டார். GTN: systolic BP <90 இருந்தால் கொடுக்கக்கூடாது. அனைத்து 6 மையங்களின் முதலுதவி கிட்டில் BP மானிட்டர் சேர்க்கப்பட்டது. நிலை: மூடப்பட்டது."
        }
    },
]


def search_documents(query: str):
    q = query.lower()

    # Source-type filter keywords
    source_filters = {
        "capa": "CAPA",
        "wiki": "Wiki",
        "slack": "Slack",
        "teams": "Teams",
        "batch record": "Batch Records",
        "bpr": "Batch Records",
        "sop": "QMS",
        "stability": "QMS",
        "deviation": "QMS",
    }
    active_source_filter = None
    for kw, src in source_filters.items():
        if kw in q:
            active_source_filter = src
            break

    scored = []
    for doc in KNOWLEDGE_DOCS:
        # Skip if source filter is active and doesn't match
        if active_source_filter and doc["source"] != active_source_filter:
            continue

        score = 0
        if doc["id"].lower() in q:
            score += 10
        for token in q.split():
            if len(token) > 2 and token in doc["content"].lower():
                score += 2
            if len(token) > 2 and token in doc["title"].lower():
                score += 3

        # General cold-chain / product queries always match core docs
        general_match = any(kw in q for kw in [
            "sop", "excursion", "insulin", "temp", "b-2291", "cold", "stock",
            "deviation", "adverse", "rash", "capa", "slack", "teams", "wiki",
            "batch", "stability", "hold", "qa",
            # Vaccines
            "vaccine", "covaxin", "bcg", "mmr", "aefi", "vvm", "ilr", "immunis",
            "reconstitut", "vial", "shake test", "freeze",
            # Biologics
            "adalimumab", "humira", "trastuzumab", "herceptin", "monoclonal",
            "biologic", "lvef", "infusion reaction", "immunogenicity",
            # Blood products
            "blood", "ffp", "plasma", "platelet", "rbc", "transfusion",
            "haemolytic", "haemovigilance", "cross-match", "agitator",
            "prbc", "packed red", "fnhtr", "taco",
            # Oncology
            "paclitaxel", "taxol", "carboplatin", "fluorouracil", "5-fu",
            "cytotoxic", "oncology", "chemotherapy", "bsa", "bsc", "spill",
            "overdose", "cpoe", "cancer", "chemo",
            # Fever tablets
            "paracetamol", "ibuprofen", "aspirin", "fever", "tablet", "dolo",
            "crocin", "calpol", "brufen", "combiflam", "sumo", "dispirin",
            "ecosprin", "reye", "hepatotoxic", "antipyretic", "nsaid",
            "temperature", "pyrexia", "bukhar", "jwaram", "kaichal",
            "hydrolysis", "acetic acid", "vinegar", "blister", "coa", "assay",
            # Pimples / Acne
            "pimple", "acne", "benzoyl", "salicylic", "clindamycin", "adapalene",
            "isotretinoin", "retinoid", "blackhead", "whitehead", "derm", "skin",
            "face wash", "gel", "mootimai", "pimplu", "munahase", "parukkal",
            # Leg pain
            "leg pain", "leg ache", "calf", "knee pain", "cramp", "dvt",
            "diclofenac", "voveran", "omnigel", "pregabalin", "gabapentin",
            "swelling", "neuropathy", "kaalu noppi", "pair dard", "kaal vali",
            # Body pain
            "body pain", "back pain", "muscle pain", "joint pain", "aceclofenac",
            "zerodol", "moov", "volini", "heat patch", "lumbar", "cervical",
            "shareer dard", "munde noppi", "udal vali", "spine",
            # Heart / Chest pain
            "chest pain", "heart pain", "angina", "heart attack", "gtn",
            "nitroglycerin", "glyceryl trinitrate", "statin", "atorvastatin",
            "rosuvastatin", "warfarin", "rivaroxaban", "cardiac", "108",
            "gullu noppi", "seene mein dard", "nenju vali", "myocardial",
            "gerd", "antacid", "pantoprazole", "omeprazole"
        ])
        if score > 0 or general_match:
            scored.append((score, doc))

    scored.sort(key=lambda x: x[0], reverse=True)
    results = [
        {
            "id": d["id"],
            "title": d["title"],
            "type": d["type"],
            "language": d["language"],
            "source": d["source"],
            "snippet": d["content"],
            "translations": d["translations"]
        }
        for _, d in scored[:5]  # Return top 5 most relevant
    ]

    # Fallback: return top 3 core docs
    if not results:
        results = [
            {
                "id": d["id"],
                "title": d["title"],
                "type": d["type"],
                "language": d["language"],
                "source": d["source"],
                "snippet": d["content"],
                "translations": d["translations"]
            }
            for d in KNOWLEDGE_DOCS[:3]
        ]

    # Merge Confluence wiki results — append up to 2 wiki pages that aren't
    # already covered by the local knowledge base results.
    try:
        wiki_docs = search_confluence(query, limit=3)
        existing_ids = {r["id"] for r in results}
        for wd in wiki_docs:
            if wd["id"] not in existing_ids:
                results.append(wd)
                existing_ids.add(wd["id"])
                if len(results) >= 7:
                    break
    except Exception as e:
        print(f"[Confluence] Merge error (skipping): {e}", flush=True)

    # Merge Vertex AI RAG results — semantic search over indexed corpus.
    # Falls back to local embeddings when VERTEX_RAG_CORPUS is not configured.
    try:
        rag_docs = rag_search(query, top_k=2)
        existing_ids = {r["id"] for r in results}
        for rd in rag_docs:
            if rd.get("id") not in existing_ids:
                results.append({
                    "id": rd.get("id", f"RAG-{len(results)}"),
                    "title": rd.get("title", rd.get("id", "RAG Result")),
                    "type": rd.get("type", "RAG"),
                    "language": rd.get("language", "EN"),
                    "source": rd.get("source", "RAG"),
                    "snippet": rd.get("content", rd.get("snippet", "")),
                    "translations": rd.get("translations", {}),
                })
                if len(results) >= 9:
                    break
    except Exception as e:
        print(f"[RAG] Merge error (skipping): {e}", flush=True)

    # Merge Document AI scanned records — COAs, batch records, temp logs, prescriptions.
    # Real OCR runs when DOCUMENT_AI_PROCESSOR_ID is set; otherwise uses mock index.
    try:
        scanned_docs = search_scanned_docs(query, top_k=2)
        existing_ids = {r["id"] for r in results}
        for sd in scanned_docs:
            if sd["id"] not in existing_ids:
                results.append(sd)
                existing_ids.add(sd["id"])
                if len(results) >= 11:
                    break
    except Exception as e:
        print(f"[DocumentAI] Merge error (skipping): {e}", flush=True)

    # Merge SharePoint + Drive connector results (permission-aware).
    # Uses field_operator permissions by default — agents with higher roles
    # will surface additional documents.
    try:
        connector_docs = search_all_connectors(query, top_k=2, user_role="field_operator")
        existing_ids = {r["id"] for r in results}
        for cd in connector_docs:
            if cd["id"] not in existing_ids:
                results.append({
                    "id":           cd["id"],
                    "title":        cd["title"],
                    "type":         cd.get("type", "Enterprise Document"),
                    "language":     cd.get("language", "EN"),
                    "source":       cd.get("source", "Connector"),
                    "snippet":      cd.get("snippet", ""),
                    "translations": cd.get("translations", {}),
                })
                existing_ids.add(cd["id"])
                if len(results) >= 13:
                    break
    except Exception as e:
        print(f"[Connectors] Merge error (skipping): {e}", flush=True)

    return results
