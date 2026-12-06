try:
    from backend.security_guard import security_middleware
except ImportError:
    from security_guard import security_middleware
from google.cloud.firestore_v1.base_query import FieldFilter
import re
"""FastAPI WebSocket & REST Server for VaaniRx GxP Voice Agent."""

import os
import json
import time
import uuid
import base64
import asyncio
from typing import Dict, Any, Optional
from datetime import datetime, timezone

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from google import genai
from google.genai import types

from .db import init_and_seed_db, get_db, reset_demo_data
from .tools import (
    make_tools,
    execute_gxp_action,
)
from .knowledge import KNOWLEDGE_DOCS
from .bigquery_logger import log_event as bq_log
from .tracer import Span
from .safety import check as safety_check
from .flash_summary import generate_shift_summary
from .rag import rag_search
from .mcp_server import knowledge_mcp, gxp_mcp, safety_mcp
from .document_ai import process_document, search_scanned_docs, MOCK_SCANNED_DOCS
from .cloud_storage import upload_bytes, list_blobs, bucket_exists
from .cloud_logging_client import log as clog, get_recent_logs, is_ready as clog_ready
from .connectors import search_all_connectors, get_connector_status
from .governance import get_governance_summary, get_agent_versions, get_permissions, get_usage_stats
from .enterprise import (
    get_wms_holds, get_wms_inventory, place_wms_hold,
    get_tickets, create_ticket,
    get_crm_records, create_crm_record,
    get_pv_cases, create_pv_case,
    enterprise_summary,
)
from .gxp_user_lookup import get_qa_lead

load_dotenv()

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")
LOCATION = "us-central1"
MODEL_NAME = "gemini-live-2.5-flash-native-audio"

app = FastAPI(
    title="VaaniRx GxP Voice Agent Backend",
    version="1.0.0",
    description="Compliance-grade hands-free voice agent powered by Gemini Live API & Google Cloud Firestore"
)
app.middleware('http')(security_middleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://vaanirx-backend-242146503340.us-central1.run.app", "https://project-50446650-ad20-466e-aea.web.app", "https://project-50446650-ad20-466e-aea.firebaseapp.com", "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

try:
    from .gxp_routes import router as gxp_router
    app.include_router(gxp_router)
    print("[VaaniRx] GxP database routes mounted at /api/gxp")
except Exception as _gxp_err:
    print(f"[VaaniRx] GxP routes unavailable (DB not configured): {_gxp_err}")

try:
    from .inventory_routes import router as inv_router
    app.include_router(inv_router)
    print("[VaaniRx] Inventory v2 routes mounted at /api/v2")
except Exception as _inv_err:
    print(f"[VaaniRx] Inventory v2 routes unavailable: {_inv_err}")

# ─────────────────────────────────────────────────────────────────────────────
# Login — Firestore-backed PIN auth
# ─────────────────────────────────────────────────────────────────────────────

class _LoginRequest(BaseModel):
    user_id: str
    pin: str

@app.post("/api/auth/login")
def login(body: _LoginRequest):
    from .db import authenticate_user_firestore
    from fastapi import HTTPException as _HTTP
    try:
        u = authenticate_user_firestore(body.user_id, body.pin)
    except ValueError as e:
        raise _HTTP(status_code=401, detail=str(e))
    return {
        "user_id": u["user_id"],
        "full_name": u["full_name"],
        "role": u["role"],
        "preferred_language": u.get("preferred_language", "English"),
        "assigned_location_ids": u.get("assigned_location_ids", []),
    }




@app.on_event("startup")
def startup_event():
    print(f"[VaaniRx Startup] Connecting to Firestore project '{PROJECT_ID}'...")
    try:
        init_and_seed_db()
        print("[VaaniRx Startup] Firestore initialization successful.")
        clog("SERVER_STARTUP", severity="INFO", details=f"Firestore connected. project={PROJECT_ID}")
    except Exception as e:
        print(f"[VaaniRx Startup Warning] Firestore init error: {e}")
        clog("SERVER_STARTUP_ERROR", severity="WARNING", details=str(e))

# Helper: Language Detector

STOP_WORDS = {
    "stop", "wait", "hold", "pause", "cancel", "quiet", "shut",
    "aagu", "agu", "aapandi", "apandi", "aapu", "apu", "వద్దు", "ఆగు", "ఆపండి",
    "ruko", "rukiye", "bas", "band", "chup", "thairo", "रुको", "रुकिए", "बस", "बंद",
    "niruthu", "niruthunga", "podhum", "நிறுத்து", "நிறுத்துங்கள்", "போதும்",
    "nillu", "nillisi", "saaku", "ನಿಲ್ಲು", "ನಿಲ್ಲಿಸಿ", "ಸಾಕು",
    "nirthu", "nirthoo", "mathi", "നിർത്തൂ", "മതി",
    "thamb", "thamba", "थांब", "थांबा",
    "thamo", "thamun", "roko", "thambho", "ruk",
    "para", "alto", "detente", "arrete", "stopp", "halt", "qif", "yamete", "tomare"
}

def has_stop_command(text: str) -> bool:
    tokens = set(re.sub(r"[^\w\s\u0900-\u0dff\u0600-\u06ff\u3040-\u30ff]", " ", text.lower()).split())
    return bool(tokens & STOP_WORDS)

def detect_language(text: str) -> str:
    t = re.sub(r"[^\w\s\u0900-\u0dff\u0600-\u06ff]", " ", text.lower()).strip()
    words = set(t.split())
    if not t:
        return "Auto-detected"

    if any("\u0c00" <= c <= "\u0c7f" for c in text):
        return "Telugu + English"
    if any("\u0b80" <= c <= "\u0bff" for c in text):
        return "Tamil"
    if any("\u0c80" <= c <= "\u0cff" for c in text):
        return "Kannada"
    if any("\u0d00" <= c <= "\u0d7f" for c in text):
        return "Malayalam"
    if any("\u0980" <= c <= "\u09ff" for c in text):
        return "Bengali"
    if any("\u0a80" <= c <= "\u0aff" for c in text):
        return "Gujarati"
    if any("\u0a00" <= c <= "\u0a7f" for c in text):
        return "Punjabi"
    if any("\u0b00" <= c <= "\u0b7f" for c in text):
        return "Odia"
    if any("\u0600" <= c <= "\u06ff" for c in text):
        return "Urdu"
    if any("\u0900" <= c <= "\u097f" for c in text):
        marathi_deva = {"आहे", "आहेत", "नाही", "म्हणजे", "काय", "कसे", "कुठे", "करा", "सांगा"}
        return "Marathi" if (words & marathi_deva) else "Hindi"

    lexicons = [
        ("Telugu + English", {
            "ela", "unnaru", "unnav", "undi", "unnayi", "unnaaru", "ledu", "levu",
            "cheppandi", "cheppu", "cheyyandi", "cheyyali", "cheyyocha", "chestunnanu",
            "enti", "entha", "ekkada", "eppudu", "enduku", "evaru", "idi", "adi",
            "naaku", "neeku", "meeru", "nenu", "manam", "ikkada", "akkada",
            "ivvandi", "ivvu", "vellindi", "vachindi", "aagu", "avunu", "kaadu",
            "bagundi", "baagundi", "kavali", "kaavali", "nimishaalu", "telusa",
            "telusaa", "namaskaram", "dhanyavadalu", "prakaram", "mandulu", "jwaram"
        }),
        ("Hindi", {
            "kya", "hai", "hain", "ho", "hoon", "nahi", "nahin", "kaise", "kaisa",
            "kahan", "kab", "kyun", "kaun", "kitna", "kitne", "kitni", "batao",
            "bataiye", "karo", "kijiye", "chahiye", "mera", "meri", "mere", "aap",
            "hum", "tum", "yahan", "wahan", "abhi", "jaldi", "theek", "accha",
            "bahut", "dawai", "bukhar", "dard", "namaste", "shukriya", "kripya",
            "mein", "se", "ko", "aur", "lekin", "haan", "ji"
        }),
        ("Tamil", {
            "enna", "eppadi", "eppo", "enge", "enga", "yaar", "ethana", "evalavu",
            "irukku", "irukkeenga", "irunga", "illai", "illa", "sollunga", "sollu",
            "pannunga", "pannalaam", "pannalaama", "vendum", "venum", "vendaam",
            "vanakkam", "nandri", "sari", "rombha", "romba", "ippo", "inga", "anga",
            "naan", "neenga", "enakku", "ungalukku", "idhu", "adhu", "theriyuma",
            "theriyum", "theriyadhu", "valikidhu", "vanthurukku", "marundhu"
        }),
        ("Kannada", {
            "hegiddira", "hegide", "enu", "elli", "yavaga", "yaake", "yaaru", "eshtu",
            "ide", "illa", "heli", "helri", "maadi", "madri", "nodi", "nodri",
            "beku", "beda", "banni", "hogri", "naanu", "neevu", "nanna", "nimma",
            "illi", "alli", "idu", "adu", "aagide", "namaskara", "dhanyavadagalu"
        }),
        ("Malayalam", {
            "enthanu", "engane", "evide", "eppol", "enthinu", "aaru", "ethra",
            "aanu", "alla", "undu", "illa", "parayoo", "paranju", "cheyyoo",
            "venam", "venda", "njaan", "ningal", "ivide", "avide", "ithu", "athu",
            "ariyamo", "namaskaram", "nandi", "sheri", "valare"
        }),
        ("Marathi", {
            "aahe", "aahet", "naahi", "nahi", "kay", "kasa", "kashi", "kase",
            "kuthe", "kevha", "kaay", "kiti", "sanga", "sangto", "kara", "karto",
            "mala", "tula", "tumhi", "mi", "ithe", "tithe", "mhanje", "ho",
            "namaskar", "dhanyawad", "aushadh", "dukhata"
        }),
        ("Bengali", {
            "kemon", "acho", "achen", "ki", "kothay", "kokhon", "keno", "ke",
            "koto", "bolo", "bolun", "koro", "korun", "hobe", "ache", "nei",
            "ami", "apni", "tumi", "ekhane", "okhane", "bhalo", "thik", "nomoshkar"
        }),
        ("Gujarati", {
            "kem", "cho", "chhe", "nathi", "shu", "kya", "kyare", "ketla",
            "kaho", "karo", "joiye", "hu", "tame", "ahi", "tya", "saru", "aabhar"
        }),
        ("Punjabi", {
            "kiddan", "haal", "hanji", "ki", "kithhe", "kadon", "kyon", "kaun",
            "kinna", "dasso", "karo", "chahida", "main", "tusi", "ethe", "othe",
            "vadiya", "theek", "sat", "sri", "akaal", "shukriya"
        }),
        ("Spanish", {"hola", "como", "estas", "donde", "esta", "cuanto", "gracias", "por", "favor", "buenos", "dias", "necesito", "ayuda"}),
        ("French", {"bonjour", "comment", "allez", "vous", "ou", "est", "combien", "merci", "sil", "plait", "besoin", "aide"}),
        ("German", {"hallo", "wie", "geht", "wo", "ist", "wieviel", "danke", "bitte", "hilfe", "brauche"}),
        ("Arabic", {"marhaba", "kayfa", "haluk", "ayna", "kam", "shukran", "min", "fadlak"}),
    ]

    best_lang = None
    best_hits = 0
    for lang, vocab in lexicons:
        hits = len(words & vocab)
        if hits > best_hits:
            best_hits = hits
            best_lang = lang

    if best_lang and best_hits >= 1:
        return best_lang

    english_markers = {"what", "where", "when", "how", "why", "who", "which", "can", "could", "tell", "check", "show", "give", "please", "the", "is", "are", "for", "batch", "stock", "temperature", "tablet", "tablets", "available", "locations", "english"}
    if len(words & english_markers) >= 1:
        return "English"

    return "Auto-detected"


# REST Endpoints
@app.get("/api/status")
def get_status():
    return {
        "status": "ONLINE",
        "project": PROJECT_ID,
        "location": LOCATION,
        "model": MODEL_NAME,
        "auth": "Google Cloud Application Default Credentials (ADC)",
        "gxp_guardrail_pin": "****",
        "target_batch": "B-2291"
    }

@app.get("/api/batches")
def get_batches():
    db = get_db()
    docs = db.collection("batches").stream()
    return [d.to_dict() for d in docs]

@app.get("/api/inventory")
def get_inventory():
    db = get_db()
    docs = db.collection("inventory").stream()
    return [d.to_dict() for d in docs]

@app.get("/api/deviations")
def get_deviations():
    db = get_db()
    docs = db.collection("deviations").stream()
    return [d.to_dict() for d in docs]

@app.get("/api/audit-logs")
def get_audit_logs():
    db = get_db()
    docs = db.collection("audit_logs").stream()
    return [d.to_dict() for d in docs]

@app.get("/api/adverse-events")
def get_adverse_events():
    db = get_db()
    docs = db.collection("adverse_events").stream()
    return [d.to_dict() for d in docs]

@app.get("/api/knowledge")
def get_knowledge():
    return KNOWLEDGE_DOCS

@app.get("/api/sop-addenda")
def get_sop_addenda():
    db = get_db()
    docs = db.collection("sop_addenda").order_by("created_at", direction="DESCENDING").limit(20).stream()
    return [d.to_dict() for d in docs]

class AddendumApprovalRequest(BaseModel):
    addendum_id: str
    reviewer: str = Field(default_factory=lambda: f"{get_qa_lead()} (QA Lead)")

@app.post("/api/sop-addenda/{doc_id}/approve")
def approve_addendum(doc_id: str, payload: AddendumApprovalRequest):
    db = get_db()
    now_iso = datetime.now(timezone.utc).isoformat()
    ref = db.collection("sop_addenda").document(doc_id)
    ref.update({
        "status": "APPROVED",
        "reviewed_by": payload.reviewer,
        "reviewed_at": now_iso
    })
    return {"status": "APPROVED", "doc_id": doc_id, "reviewed_by": payload.reviewer}

@app.get("/api/change-requests")
def get_change_requests():
    db = get_db()
    docs = db.collection("change_requests").order_by("created_at", direction="DESCENDING").limit(50).stream()
    return [d.to_dict() for d in docs]

class ChangeApprovalRequest(BaseModel):
    request_id: str
    reviewer: str = Field(default_factory=lambda: f"{get_qa_lead()} (QA Lead)")

@app.post("/api/change-requests/{doc_id}/approve")
def approve_change_request(doc_id: str, payload: ChangeApprovalRequest):
    db = get_db()
    now_iso = datetime.now(timezone.utc).isoformat()
    ref = db.collection("change_requests").document(doc_id)
    ref.update({
        "status": "APPROVED_BY_QA",
        "approved_by": payload.reviewer,
        "reviewed_at": now_iso,
        "review_note": f"Manually approved by {payload.reviewer} via Command Center."
    })
    return {"status": "APPROVED_BY_QA", "doc_id": doc_id, "approved_by": payload.reviewer}

@app.post("/api/change-requests/{doc_id}/reject")
def reject_change_request(doc_id: str, payload: ChangeApprovalRequest):
    db = get_db()
    now_iso = datetime.now(timezone.utc).isoformat()
    ref = db.collection("change_requests").document(doc_id)
    ref.update({
        "status": "REJECTED",
        "approved_by": payload.reviewer,
        "reviewed_at": now_iso,
        "review_note": f"Rejected by {payload.reviewer} via Command Center."
    })
    return {"status": "REJECTED", "doc_id": doc_id}

class OfflineActionRequest(BaseModel):
    action_type: str
    payload: dict
    queued_at: str
    offline_id: str

@app.post("/api/offline-sync")
def post_offline_sync(items: list[OfflineActionRequest]):
    """Accepts a batch of actions queued while the device was offline."""
    db = get_db()
    now_iso = datetime.now(timezone.utc).isoformat()
    results = []
    for item in items:
        sync_ref = db.collection("offline_sync_log").document(item.offline_id)
        sync_ref.set({
            "offline_id": item.offline_id,
            "action_type": item.action_type,
            "payload": item.payload,
            "queued_at": item.queued_at,
            "synced_at": now_iso,
            "status": "SYNCED"
        })
        results.append({"offline_id": item.offline_id, "status": "SYNCED"})
    return {"synced": len(results), "results": results}

@app.post("/api/reset")
def post_reset():
    return reset_demo_data()

class ActionRequest(BaseModel):
    action: str = "HOLD_AND_DEVIATION"
    batch_id: str = "B-2291"
    pin: str

@app.post("/api/execute-action")
def post_execute_action(payload: ActionRequest):
    result = execute_gxp_action(payload.action, payload.batch_id, payload.pin)
    sev = "NOTICE" if result.get("success") else "WARNING"
    clog("GXP_ACTION", severity=sev, batch_id=payload.batch_id,
         details=f"action={payload.action} success={result.get('success')} pin_verified={result.get('pin_verified')}")
    return result

@app.post("/api/undo-action")
def post_undo_action():
    db = get_db()
    now_iso = datetime.now(timezone.utc).isoformat()
    db.collection("batches").document("B-2291").update({
        "status": "RELEASED",
        "updated_at": now_iso,
        "hold_reason": "Action revoked by operator within 60s window."
    })
    # Update deviation status
    dev_ref = db.collection("deviations").document("DEV-2026-0412")
    if dev_ref.get().exists:
        dev_ref.update({
            "status": "REVOKED_WITHIN_60S",
            "revoked_at": now_iso
        })
    # Add audit log
    db.collection("audit_logs").document(f"Audit-REVOKE-{int(time.time())}").set({
        "audit_id": f"Audit #REVOKE-{int(time.time()) % 10000}",
        "batch_id": "B-2291",
        "action": "REVOKE_BATCH_HOLD",
        "operator": "Field Logistics Supervisor (Undo Invoked)",
        "timestamp": now_iso,
        "alcoa_plus_compliant": True,
        "details": "Batch hold revoked within 60s emergency window."
    })
    return {"status": "REVOKED", "batch_status": "RELEASED", "timestamp": now_iso}

SYSTEM_INSTRUCTION = (
    "STRICT VOICE PIN & QA APPROVAL POLICY: 1) NEVER reveal, hint at, or auto-fill any Voice PIN value to any user. 2) Only users with role admin or qa_lead are authorized to use a Voice PIN. 3) NEVER ask a field_operator (Cold Room Associate) for the master GxP Voice E-Sign PIN. Before calling execute_gxp_action, ALWAYS speak aloud clearly: 'Please provide your personal User PIN to submit this request for QA approval.' Wait for the user to speak their 4-digit User PIN first — NEVER call execute_gxp_action with an empty PIN. 4) Once the operator speaks their unique User PIN, submit the movement request to the QA approval queue (never auto-approve or bypass QA review for field_operator) and confirm it has been sent to QA for approval. 5) Only users with role admin or qa_lead who speak their authorized Voice PIN can execute/approve movements directly. You are VaaniRx, a pharma cold-chain voice agent.\n\n"
    "RULE 1 - UNIVERSAL LANGUAGE MIRRORING (HIGHEST PRIORITY, EVERY TURN):\n"
    "- Support ALL languages. Even 2 words in any language → switch immediately and reply ONLY in that language.\n"
    "- Telugu → Telugu. Hindi → Hindi. Tamil → Tamil. English → English. Never carry over previous language.\n"
    "- If a prompt starts with RESPOND IN <LANG>:, obey it strictly.\n\n"
    "RULE 2 - TOOLS (always call before answering):\n"
    "check_stock, execute_gxp_action, calc_excursion, search_knowledge, log_adverse_event, teach_vaanirx, log_mr_visit, request_change_approval.\n\n"
    "RULE 3 - HOLD / DISPATCH / RESERVE / RETURN WORKFLOW (follow exactly):\n"
    "When user says 'hold batch B-2345', 'dispatch 50 units to Chennai', 'release stock to Madurai', 'return 3 dispatched units from B-2138', or similar:\n"
    "  Step 1: Call check_stock(hub_or_sku=<batch_id>) to get available quantity and product name.\n"
    "          For DISPATCH: also identify the destination location. City name → location_id mapping:\n"
    "            Hyderabad=LOC-HYD-CR3, Chennai/Madras=LOC-MAA-FZ1, Madurai=LOC-MDU-FLD,\n"
    "            Bengaluru/Bangalore=LOC-BLR-01, Delhi=LOC-DEL-01, Mumbai=LOC-MUM-01, Lucknow=LOC-LKO-01.\n"
    "            If user mentions a city not in this list, use check_stock to find batches at that city.\n"
    "  Step 2: Read back the action in the user's language and ask for Voice PIN.\n"
    "          Example hold: 'I will put 100 units of Rabies Vaccine from batch B-2345 on hold. Please say your 4-digit Voice PIN to confirm.'\n"
    "          Example dispatch: 'I will dispatch 60 units of Adalimumab from batch B-3824 to Chennai (LOC-MAA-FZ1). Please say your 4-digit Voice PIN to confirm.'\n"
    "          Example return: 'I will return 3 dispatched units of Adalimumab from batch B-2138 back to available stock. Please say your 4-digit Voice PIN to confirm.'\n"
    "  Step 3: User says their PIN. Pass EXACTLY what the user said as the pin parameter.\n"
    "          For HOLD: execute_gxp_action(action='HOLD', batch_id='B-2345', pin='<pin>', qty=100, reason='Voice hold request').\n"
    "          For DISPATCH: execute_gxp_action(action='DISPATCH', batch_id='B-3824', pin='<pin>', qty=60, reason='Voice dispatch', destination_location_id='LOC-MAA-FZ1').\n"
    "          For RESERVE: action='RESERVE'. If user does not specify qty, pass qty=0 (means all available).\n"
    "          For RETURN_DISPATCH: execute_gxp_action(action='RETURN_DISPATCH', batch_id='B-2138', pin='<pin>', qty=3, reason='Voice return dispatch').\n"
    "          ALWAYS pass destination_location_id for DISPATCH — this credits the destination stock automatically.\n"
    "  Step 4: Confirm result in 1 sentence: 'Done — 3 dispatched units from B-2138 have been returned to available stock.'\n"
    "CRITICAL PIN RULES:\n"
    "- NEVER say, repeat, or reveal the PIN value under any circumstance — not even to confirm it.\n"
    "- NEVER tell the user what the correct PIN is. NEVER say '****' or any PIN digits aloud.\n"
    "- If the PIN is wrong, say only: 'PIN verification failed. Please try again.'\n"
    "- NEVER execute a GxP action without receiving a PIN from the user first.\n"
    "- NEVER skip the read-back step.\n"
    "If execute_gxp_action returns success=False, tell the user the error message WITHOUT revealing the PIN.\n\n"
    "RULE 4 - INSTANT BARGE-IN:\n"
    "If the user says STOP (aagu / ruko / niruthu / nillu / thamba in any language) → immediately stop speaking and answer the new question.\n\n"
    "RULE 5 - SPOKEN ANSWER LENGTH:\n"
    "1-2 sentences maximum. Never read out full tables, IDs, or audit numbers aloud.\n"
)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("[WebSocket] Frontend client connected.")


    # Broadcaster to send JSON packets to this WebSocket
    async def send_ws_json(event_type: str, data: Dict[str, Any]):
        try:
            await websocket.send_text(json.dumps({"type": event_type, "payload": data}))
        except Exception as e:
            print(f"[WebSocket Send Error] type={event_type} error={type(e).__name__}: {e}", flush=True)
            # If the connection is gone, stop all background tasks immediately.
            stop_event.set()

    # Assign a unique session ID for BigQuery / tracing correlation
    session_id = str(uuid.uuid4())[:12]

    # Buffer incoming messages until the user sends their first real input.
    # Also capture an optional SESSION_INIT message that carries a resumption handle
    # and operator ID sent by the frontend on reconnect.
    buffered_msgs = []
    resume_handle: Optional[str] = None
    operator_id: str = "field_operator"
    operator_role: str = "field_operator"
    operator_name: str = ""
    try:
        while True:
            msg_text = await asyncio.wait_for(websocket.receive_text(), timeout=120.0)
            msg = json.loads(msg_text)
            if msg.get("type") == "SESSION_INIT":
                resume_handle  = msg.get("session_handle") or None
                operator_id    = msg.get("operator_id") or "field_operator"
                operator_role  = msg.get("operator_role") or "field_operator"
                operator_name  = msg.get("operator_name") or ""
                print(f"[SessionInit] operator={operator_id} role={operator_role} handle={resume_handle!r}", flush=True)
                continue
            if msg.get("type") in ("USER_TEXT", "USER_AUDIO", "AUDIO_STREAM_START", "AUDIO_STREAM_END"):
                buffered_msgs.append(msg)
                break
            # Silently drop INTERRUPT and other pre-session messages.
    except asyncio.TimeoutError:
        print("[WebSocket] Idle client timed out before sending input. Closing.")
        return
    except WebSocketDisconnect:
        return
    except Exception:
        return

    # Build a live inventory snapshot from inventory_batches to inject into the
    # system instruction so the agent can answer stock questions immediately
    # without waiting for the user to call check_stock.
    def _build_inventory_context() -> str:
        try:
            db = get_db()
            hub_totals: dict = {}
            for doc in db.collection("inventory_batches").stream():
                b = doc.to_dict()
                hub = (b.get("hub") or b.get("location_name") or
                       b.get("city_name") or b.get("location_id") or "Unknown")
                if hub == "Unknown":
                    continue
                avail = b.get("available_qty", b.get("qty_available", b.get("quantity", 0)))
                hold  = b.get("qty_on_hold", 0)
                if hub not in hub_totals:
                    hub_totals[hub] = {"available": 0, "on_hold": 0, "batches": 0}
                hub_totals[hub]["available"] += avail
                hub_totals[hub]["on_hold"]   += hold
                hub_totals[hub]["batches"]   += 1
            if not hub_totals:
                # Fallback to legacy collection
                for doc in db.collection("inventory").stream():
                    b = doc.to_dict()
                    hub = b.get("hub", "Unknown")
                    if hub == "Unknown":
                        continue
                    if hub not in hub_totals:
                        hub_totals[hub] = {"available": 0, "on_hold": 0, "batches": 0}
                    hub_totals[hub]["available"] += b.get("quantity", 0)
                    hub_totals[hub]["batches"]   += 1
            if not hub_totals:
                return ""
            lines = ["CURRENT INVENTORY SNAPSHOT (read at shift start):"]
            for hub, v in sorted(hub_totals.items()):
                lines.append(
                    f"  {hub}: {v['available']:,} available, "
                    f"{v['on_hold']:,} on hold, "
                    f"{v['batches']} batch(es)"
                )
            return "\n".join(lines)
        except Exception as e:
            print(f"[SessionInit] inventory snapshot failed: {e}", flush=True)
            return ""

    # Cache inventory snapshot for 2 minutes — avoids a Firestore scan on every connect
    _inv_cache = getattr(websocket_endpoint, "_inv_cache", None)
    _inv_expiry = getattr(websocket_endpoint, "_inv_expiry", 0)
    import time as _time
    if _inv_cache is None or _time.monotonic() > _inv_expiry:
        _inv_cache = _build_inventory_context()
        websocket_endpoint._inv_cache = _inv_cache
        websocket_endpoint._inv_expiry = _time.monotonic() + 120
    inventory_context = _inv_cache

    session_instruction = SYSTEM_INSTRUCTION
    if operator_name:
        session_instruction = (
            f"The logged-in operator is {operator_name} (role: {operator_role}, id: {operator_id}).\n\n"
            + session_instruction
        )
    if inventory_context:
        session_instruction = session_instruction + "\n\n" + inventory_context

    # Create per-session tool functions bound to this WebSocket's send_ws_json.
    # This avoids the global emitter race when multiple clients connect concurrently.
    session_tools = make_tools(emit=send_ws_json, operator_id=operator_id)
    ga = session_tools["execute_gxp_action"]
    la = session_tools["log_adverse_event"]

    # Initialize Gemini Vertex Client using ADC
    genai_client = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)

    # Session resumption config: pass saved handle when reconnecting so Gemini
    # restores conversation context without re-sending the full history.
    resumption_cfg = types.SessionResumptionConfig(handle=resume_handle) if resume_handle else types.SessionResumptionConfig()

    session_instruction += "\nYou have real-time access to the operator's Stock Notifications tab via check_notifications and check_request_status. Whenever asked about notifications, approvals, or rejections (or when a [NOTIFICATION_UPDATE] arrives), state clearly which requests were APPROVED or REJECTED, including request ID, batch ID, and reason.\n"
    live_config = types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        system_instruction=types.Content(parts=[types.Part.from_text(text=session_instruction)]),
        tools=[
            session_tools["search_knowledge"],
            session_tools["calc_excursion"],
            session_tools["check_stock"],
            session_tools["execute_gxp_action"],
            session_tools["log_adverse_event"],
            session_tools["teach_vaanirx"],
            session_tools["log_mr_visit"],
            session_tools["request_change_approval"],
        ],
        session_resumption=resumption_cfg,
        output_audio_transcription=types.AudioTranscriptionConfig(),
        input_audio_transcription=types.AudioTranscriptionConfig(language_codes=[]),
        # Server-side VAD: Gemini detects speech start/end automatically.
        # INTERRUPT_AND_WAIT stops the model speaking when the user starts talking,
        # then resumes once the user finishes — giving natural barge-in behaviour.
        realtime_input_config=types.RealtimeInputConfig(
            automatic_activity_detection=types.AutomaticActivityDetection(
                disabled=False,
                start_of_speech_sensitivity=types.StartSensitivity.START_SENSITIVITY_LOW,
                end_of_speech_sensitivity=types.EndSensitivity.END_SENSITIVITY_LOW,
                prefix_padding_ms=300,
                silence_duration_ms=1000,
            ),
            activity_handling=types.ActivityHandling.START_OF_ACTIVITY_INTERRUPTS,
        ),
    )

    stop_event = asyncio.Event()
    turn_start_time = 0.0
    first_audio_sent = False

    # Buffers for auto Flash-Lite shift summary generated at session end
    session_transcript: list[dict] = []   # {role, text}
    session_gxp_actions: list[dict] = []  # {action, batch_id, details}
    session_last_lang: str = ""  # empty until first language detected

    bq_log("SESSION_START", session_id=session_id, operator=operator_id,
           details=f"resumed={bool(resume_handle)}")
    clog("SESSION_START", severity="INFO", session_id=session_id,
         operator=operator_id, details=f"resumed={bool(resume_handle)}")

    try:
        async with genai_client.aio.live.connect(model=MODEL_NAME, config=live_config) as session:
            resumed = bool(resume_handle)
            print(f"[Gemini Live] Connected to {MODEL_NAME} (resumed={resumed}).", flush=True)
            await send_ws_json("SESSION_READY", {
                "model": MODEL_NAME, "status": "READY",
                "resumed": resumed, "session_id": session_id,
            })

            # Task 1: Receive from Gemini Live and stream to WebSocket
            async def receive_from_gemini():
                nonlocal first_audio_sent, turn_start_time, session_last_lang
                # gemini-live-2.5-flash-native-audio fires an intermediate TURN_COMPLETE
                # after tool calls (no audio), then needs a follow-up prompt to generate
                # the spoken response. pending_tool_turn suppresses that intermediate
                # TURN_COMPLETE from reaching the frontend.
                pending_tool_turn = False
                last_spoken_lang: Optional[str] = None
                last_output_text: str = ""
                user_utterance_buf: str = ""
                model_utterance_buf: str = ""
                lang_hint_sent_for_turn: bool = False
                last_output_text: str = ""              # Gemini's last output transcription
                try:
                    while not stop_event.is_set():
                        async for response in session.receive():
                            if stop_event.is_set():
                                break

                            # Session resumption handle — save to Firestore keyed by operator
                            if response.session_resumption_update:
                                sru = response.session_resumption_update
                                if sru.resumable and sru.new_handle:
                                    new_handle = sru.new_handle
                                    print(f"[SessionResumption] New handle received: {new_handle[:20]}…", flush=True)
                                    await send_ws_json("SESSION_HANDLE_UPDATE", {"handle": new_handle})
                                    try:
                                        db = get_db()
                                        db.collection("session_handles").document(operator_id).set({
                                            "operator_id": operator_id,
                                            "session_id": session_id,
                                            "handle": new_handle,
                                            "updated_at": datetime.now(timezone.utc).isoformat(),
                                        }, merge=True)
                                    except Exception as sh_err:
                                        print(f"[SessionResumption] Firestore save error: {sh_err}", flush=True)

                            # Tool call branch
                            if response.tool_call:
                                tool_calls = response.tool_call.function_calls
                                print(f"[Gemini Live Tool Call] {[c.name for c in tool_calls]}", flush=True)
                                tool_responses = []
                                for call in tool_calls:
                                    fn = session_tools.get(call.name)
                                    if fn:
                                        res = fn(**call.args)
                                    else:
                                        res = {"error": f"Tool {call.name} not found"}
                                    # Capture GxP/change actions for the shift summary
                                    if call.name in ("execute_gxp_action", "request_change_approval") and isinstance(res, dict):
                                        status = res.get("status", "")
                                        if status not in ("AWAITING_VERBAL_YES", "PENDING_QA_APPROVAL"):
                                            session_gxp_actions.append({
                                                "action": call.args.get("action") or call.args.get("change_type", call.name),
                                                "batch_id": call.args.get("batch_id", ""),
                                                "details": status,
                                            })
                                    tool_responses.append(types.FunctionResponse(
                                        name=call.name,
                                        id=call.id,
                                        response=res
                                    ))
                                await session.send_tool_response(function_responses=tool_responses)
                                pending_tool_turn = True

                            # Server content branch (audio, transcripts, turn complete)
                            sc = response.server_content
                            if sc:
                                if sc.interrupted:
                                    print("[Gemini Live] Interrupted by user! Emitting CLEAR_AUDIO.")
                                    await send_ws_json("CLEAR_AUDIO", {"reason": "INTERRUPTED"})

                                if sc.model_turn:
                                    for part in sc.model_turn.parts:
                                        if part.inline_data and part.inline_data.data:
                                            if not first_audio_sent and turn_start_time > 0:
                                                latency_ms = int((time.time() - turn_start_time) * 1000)
                                                first_audio_sent = True
                                                await send_ws_json("LATENCY_METRIC", {"latency_ms": latency_ms})
                                                bq_log("FIRST_AUDIO_LATENCY", session_id=session_id,
                                                       operator=operator_id, latency_ms=latency_ms,
                                                       language=last_spoken_lang)
                                            audio_b64 = base64.b64encode(part.inline_data.data).decode("utf-8")
                                            await send_ws_json("AUDIO_CHUNK", {
                                                "mime_type": part.inline_data.mime_type or "audio/pcm;rate=24000",
                                                "data": audio_b64
                                            })
                                        if part.text:
                                            await send_ws_json("AGENT_TEXT_CHUNK", {"text": part.text})

                                if sc.output_transcription and sc.output_transcription.text:
                                    chunk_out = sc.output_transcription.text
                                    model_utterance_buf = (model_utterance_buf + " " + chunk_out).strip()
                                    last_output_text = model_utterance_buf
                                    await send_ws_json("AGENT_TRANSCRIPT", {"text": last_output_text})
                                    session_transcript.append({"role": "model", "text": last_output_text})

                                # input_transcription: Gemini's transcription of the user's voice.
                                # Use it to detect the language the user actually spoke.
                                if sc.input_transcription and sc.input_transcription.text:
                                    spoken_text = sc.input_transcription.text
                                    user_utterance_buf = (user_utterance_buf + " " + spoken_text).strip()
                                    if has_stop_command(spoken_text):
                                        print(f"[Barge-In Stop] Multilingual stop word detected in: {spoken_text!r}", flush=True)
                                        await send_ws_json("CLEAR_AUDIO", {"reason": "USER_STOP_COMMAND"})
                                    spoken_lang = detect_language(user_utterance_buf)
                                    last_spoken_lang = spoken_lang
                                    session_last_lang = spoken_lang
                                    session_transcript.append({"role": "user", "text": spoken_text})
                                    await send_ws_json("LANGUAGE_DETECTED", {"language": spoken_lang})
                                    await send_ws_json("USER_TRANSCRIPT", {"text": spoken_text, "language": spoken_lang})
                                    print(f"[Language Detect] Full buffer: {user_utterance_buf[:80]!r} -> {spoken_lang}", flush=True)
                                    bq_log("VOICE_QUERY", session_id=session_id,
                                           operator=operator_id, language=spoken_lang,
                                           details=spoken_text[:256])
                                    clog("VOICE_QUERY", severity="INFO", session_id=session_id,
                                         operator=operator_id, language=spoken_lang,
                                         details=spoken_text[:200])

                                if sc.turn_complete:
                                    if pending_tool_turn and not first_audio_sent:
                                        print("[Gemini Live] Tool turn complete (no audio). Restarting receive for spoken response.", flush=True)
                                        pending_tool_turn = False
                                        break
                                    else:
                                        pending_tool_turn = False
                                        first_audio_sent = False
                                        user_utterance_buf = ""
                                        model_utterance_buf = ""
                                        lang_hint_sent_for_turn = False
                                        await send_ws_json("TURN_COMPLETE", {"status": "DONE"})

                                        # Language correction loop removed; Gemini Live mirrors user language natively.
                                            

                except asyncio.CancelledError:
                    pass
                except Exception as e:
                    print(f"[Gemini Receive Loop Exception] {e}", flush=True)

            gemini_task = asyncio.create_task(receive_from_gemini())

            # Helper: dispatch a parsed frontend message to the Gemini session
            async def handle_msg(msg: dict):
                nonlocal turn_start_time, first_audio_sent, session_last_lang
                msg_type = msg.get("type")

                if msg_type == "AUDIO_STREAM_START":
                    # User started speaking — tell Gemini to start a new activity window.
                    turn_start_time = time.time()
                    first_audio_sent = False
                    try:
                        pass
                    except Exception:
                        pass  # Older SDK versions may not support this; audio still works.

                elif msg_type == "USER_AUDIO":
                    raw_bytes = base64.b64decode(msg.get("data", ""))
                    await session.send_realtime_input(
                        audio=types.Blob(data=raw_bytes, mime_type="audio/pcm;rate=16000")
                    )

                elif msg_type == "AUDIO_STREAM_END":
                    # User stopped speaking — tell Gemini the utterance is complete.
                    try:
                        pass
                    except Exception:
                        pass

                elif msg_type == "USER_TEXT":
                    text_content = msg.get("text", "")

                    # Model Armor / local safety check — block before anything reaches Gemini
                    with Span("safety_check", {"session_id": session_id}):
                        allowed, reason = safety_check(text_content)
                    if not allowed:
                        print(f"[ModelArmor] BLOCKED: {reason}", flush=True)
                        bq_log("SAFETY_BLOCK", session_id=session_id, operator=operator_id, details=reason)
                        clog("SAFETY_BLOCK", severity="WARNING", session_id=session_id,
                             operator=operator_id, details=reason)
                        await send_ws_json("SAFETY_BLOCKED", {"reason": reason})
                        return

                    detected_lang = detect_language(text_content)
                    session_last_lang = detected_lang
                    session_transcript.append({"role": "user", "text": text_content})
                    await send_ws_json("LANGUAGE_DETECTED", {"language": detected_lang})
                    await send_ws_json("USER_TRANSCRIPT", {"text": text_content, "language": detected_lang})
                    bq_log("TEXT_QUERY", session_id=session_id, operator=operator_id,
                           language=detected_lang, details=text_content[:256])
                    clog("TEXT_QUERY", severity="INFO", session_id=session_id,
                         operator=operator_id, language=detected_lang,
                         details=text_content[:200])

                    turn_start_time = time.time()
                    first_audio_sent = False

                    text_lower = text_content.lower()
                    if "****" in text_content and any(w in text_lower for w in ["hold", "approve", "deviation", "b-2291", "action", "pin"]):
                        print(f"[GxP Guardrail] Voice authorized Voice PIN authenticated. Executing GxP Action for B-2291.", flush=True)
                        ga(action="HOLD_AND_DEVIATION", batch_id="B-2291", pin="****")

                    if any(s in text_lower for s in ["rash", "reaction", "side effect", "adverse", "allergy", "hypoglycemia", "ariguri"]):
                        print(f"[Safety Net] Ambient adverse event detected. Drafting PV safety report.", flush=True)
                        la(symptom="Severe skin rash at injection site", product="Insulin Glargine Pens", language=detected_lang)

                    # Mandatory language directive prefix — Gemini treats ALL-CAPS instructions as commands
                    with Span("gemini_send", {"session_id": session_id, "language": detected_lang}):
                        tagged_text = f"RESPOND IN {detected_lang.upper()}: {text_content}"
                        await session.send_client_content(
                            turns=[types.Content(role="user", parts=[types.Part.from_text(text=tagged_text)])],
                            turn_complete=True
                        )

                elif msg_type == "INTERRUPT":
                    print("[Frontend Action] Interrupted by user button or speech.")
                    await send_ws_json("CLEAR_AUDIO", {"reason": "USER_INTERRUPT"})

            # Replay any buffered messages collected before connect(), then continue
            try:
                for msg in buffered_msgs:
                    await handle_msg(msg)

                while not stop_event.is_set():
                    msg_text = await websocket.receive_text()
                    await handle_msg(json.loads(msg_text))

            except WebSocketDisconnect:
                print("[WebSocket] Frontend client disconnected.")
            except Exception as e:
                err_str = str(e)
                # Gemini Live keepalive ping timeout — treat as normal session end
                if "keepalive ping timeout" in err_str or "1011" in err_str or "1001" in err_str:
                    print("[WebSocket] Session ended (Gemini keepalive timeout).", flush=True)
                else:
                    print(f"[WebSocket Loop Exception] {e}", flush=True)
            finally:
                stop_event.set()
                gemini_task.cancel()

    except Exception as e:
        print(f"[Gemini Live Session Error] {e}", flush=True)
        clog("SESSION_ERROR", severity="ERROR", session_id=session_id,
             operator=operator_id, details=str(e)[:400])
        await send_ws_json("SESSION_ERROR", {"error": str(e)})
    finally:
        bq_log("SESSION_END", session_id=session_id, operator=operator_id)
        clog("SESSION_END", severity="INFO", session_id=session_id, operator=operator_id)
        # Auto-generate shift summary with Gemini Flash-Lite if session had content
        if session_transcript:
            try:
                summary_text = await asyncio.to_thread(
                    generate_shift_summary,
                    session_transcript,
                    session_gxp_actions,
                    session_last_lang,
                )
                summary_payload = {
                    "summary": summary_text,
                    "language": session_last_lang,
                    "turns": len(session_transcript),
                    "actions": len(session_gxp_actions),
                    "model": "gemini-2.5-flash",
                    "ts_utc": datetime.now(timezone.utc).isoformat(),
                }
                # Persist so the UI can fetch it even after the WebSocket closes
                try:
                    db = get_db()
                    db.collection("shift_summaries").document("latest").set(summary_payload)
                except Exception:
                    pass
                await send_ws_json("SHIFT_SUMMARY", summary_payload)
                clog("SHIFT_SUMMARY", severity="INFO", session_id=session_id,
                     operator=operator_id, details=summary_text[:300])
            except Exception as e:
                print(f"[ShiftSummary] Flash-Lite summary failed: {e}", flush=True)


# ── Session Resumption: fetch saved handle for an operator ───────────────────

@app.get("/api/session-handle/{operator_id}")
async def get_session_handle(operator_id: str):
    """Returns the last saved Gemini session handle for this operator (for reconnect)."""
    try:
        db = get_db()
        doc = db.collection("session_handles").document(operator_id).get()
        if doc.exists:
            return doc.to_dict()
        return {"handle": None}
    except Exception as e:
        return {"handle": None, "error": str(e)}


# ── BigQuery KPI endpoint ─────────────────────────────────────────────────────

@app.get("/api/kpis")
async def get_kpis():
    """
    Returns real-time KPI counts from BigQuery.
    Falls back to Firestore counts if BigQuery is not ready.
    """
    from .bigquery_logger import _client as bq_client, _ready as bq_ready, DATASET, TABLE, PROJECT_ID as BQ_PROJECT

    if bq_ready and bq_client:
        try:
            query = f"""
                SELECT
                  COUNTIF(event_type IN ('VOICE_QUERY','TEXT_QUERY')) AS queries_today,
                  COUNTIF(event_type = 'FIRST_AUDIO_LATENCY') AS turns_with_audio,
                  AVG(IF(event_type = 'FIRST_AUDIO_LATENCY', latency_ms, NULL)) AS avg_latency_ms,
                  COUNTIF(event_type = 'SESSION_START') AS sessions_today
                FROM `{BQ_PROJECT}.{DATASET}.{TABLE}`
                WHERE DATE(ts) = CURRENT_DATE('Asia/Kolkata')
            """
            results = list(bq_client.query(query).result())
            if results:
                row = results[0]
                return {
                    "queriesToday": row.queries_today or 0,
                    "avgFirstAudio": f"{int(row.avg_latency_ms or 0)} ms",
                    "actionsDone": row.turns_with_audio or 0,
                    "sessionsToday": row.sessions_today or 0,
                    "source": "bigquery",
                }
        except Exception as e:
            print(f"[BigQuery KPI] Query failed: {e}", flush=True)

    # Firestore fallback
    try:
        db = get_db()
        actions = len(list(db.collection("audit_logs").limit(50).stream()))
        return {
            "queriesToday": actions,
            "avgFirstAudio": "N/A",
            "actionsDone": actions,
            "sessionsToday": 1,
            "source": "firestore_fallback",
        }
    except Exception:
        return {"queriesToday": 0, "avgFirstAudio": "N/A", "actionsDone": 0, "source": "error"}


# ── Shift Summary endpoint (Gemini Flash) ─────────────────────────────────────

class ShiftSummaryRequest(BaseModel):
    transcript: list = []
    actions: list = []
    language: str = "English"

@app.post("/api/shift-summary")
async def post_shift_summary(payload: ShiftSummaryRequest):
    """
    Generates a GxP-compliant shift handover summary using Gemini Flash.
    Pass transcript lines, completed actions, and the operator's language.
    Persists the result to Firestore so the UI can fetch it even after session ends.
    """
    summary = await asyncio.to_thread(
        generate_shift_summary,
        payload.transcript,
        payload.actions,
        payload.language,
    )
    result = {
        "summary": summary,
        "language": payload.language,
        "turns": len(payload.transcript),
        "actions": len(payload.actions),
        "model": "gemini-2.5-flash",
        "ts_utc": datetime.now(timezone.utc).isoformat(),
    }
    try:
        db = get_db()
        db.collection("shift_summaries").document("latest").set(result)
    except Exception:
        pass
    return result


class ChatHistoryEntry(BaseModel):
    user_id: str
    role: str
    text: str
    language: str = "English"
    ts_utc: str = ""

@app.post("/api/chat-history")
async def save_chat_history(entry: ChatHistoryEntry):
    import re
    from datetime import timedelta
    masked = re.sub(r"(?i)(pin\s*(?:is|:)?\s*)(\d{4,8})", r"\1••••", entry.text.strip())
    if re.fullmatch(r"\d{4,8}", masked):
        masked = "••••"
    try:
        db = get_db()
        now_dt = datetime.now(timezone.utc)
        doc_data = {
            "user_id": entry.user_id,
            "role": entry.role,
            "text": masked,
            "language": entry.language,
            "ts_utc": entry.ts_utc or now_dt.isoformat(),
            "expires_at": now_dt + timedelta(days=15),
        }
        db.collection("chat_history").add(doc_data)
        return {"saved": True, "retention_days": 15}
    except Exception as e:
        return {"saved": False, "error": str(e)}

@app.get("/api/chat-history")
async def get_chat_history(user_id: str = Query("")):
    from datetime import timedelta
    try:
        db = get_db()
        cutoff_iso = (datetime.now(timezone.utc) - timedelta(days=15)).isoformat()
        q = db.collection("chat_history")
        if user_id:
            q = q.where("user_id", "==", user_id)
        items = []
        for snap in q.limit(300).stream():
            d = snap.to_dict() or {}
            if str(d.get("ts_utc", "")) < cutoff_iso:
                try:
                    snap.reference.delete()
                except Exception:
                    pass
                continue
            d.pop("expires_at", None)
            items.append(d)
        items.sort(key=lambda x: str(x.get("ts_utc", "")))
        return items[-100:]
    except Exception:
        return []

@app.get("/api/shift-summary/latest")
async def get_latest_shift_summary():
    """Returns the most recently generated shift summary from Firestore."""
    try:
        db = get_db()
        doc = db.collection("shift_summaries").document("latest").get()
        if doc.exists:
            return doc.to_dict()
        return {}
    except Exception as e:
        return {"error": str(e)}


# ── Document AI & Cloud Storage endpoints ────────────────────────────────────

@app.get("/api/scanned-docs")
async def get_scanned_docs():
    """Returns mock docs + any locally uploaded docs saved to Firestore."""
    db = get_db()
    uploaded = []
    try:
        for doc in db.collection("scanned_docs").order_by("uploaded_at", direction="DESCENDING").limit(100).stream():
            d = doc.to_dict()
            uploaded.append({
                "id":     d.get("doc_id", doc.id),
                "title":  d.get("title", doc.id),
                "type":   d.get("doc_type", "Uploaded Document"),
                "source": "Uploaded",
                "snippet": d.get("text_preview", ""),
            })
    except Exception:
        pass

    mock_list = [
        {"id": d["id"], "title": d["title"], "type": d["type"], "source": d["source"], "snippet": d["content"][:400]}
        for d in MOCK_SCANNED_DOCS
    ]
    all_docs = uploaded + mock_list
    return {"count": len(all_docs), "documents": all_docs}


@app.get("/api/scanned-docs/search")
async def search_scanned(q: str = Query(..., description="Search query")):
    """Full-text search over scanned records (uploaded + mock)."""
    import re as _re
    db = get_db()
    keywords = [k for k in _re.split(r"\W+", q.lower()) if len(k) > 2]

    # Search uploaded docs stored in Firestore
    uploaded_results = []
    try:
        for doc in db.collection("scanned_docs").limit(200).stream():
            d = doc.to_dict()
            text = (d.get("text_preview", "") + " " + d.get("title", "")).lower()
            if any(kw in text for kw in keywords):
                uploaded_results.append({
                    "id":      d.get("doc_id", doc.id),
                    "title":   d.get("title", doc.id),
                    "type":    d.get("doc_type", "Uploaded Document"),
                    "source":  "Uploaded",
                    "snippet": d.get("text_preview", "")[:400],
                })
    except Exception:
        pass

    mock_results = search_scanned_docs(q, top_k=5)
    results = uploaded_results + mock_results
    return {"query": q, "count": len(results), "results": results}


@app.post("/api/scanned-docs/upload")
async def upload_scanned_doc(
    file: UploadFile = File(...),
    doc_id: str = Query(default="", description="Optional document ID"),
    title: str = Query(default="", description="Optional document title"),
):
    """
    Upload a PDF or image → save locally → OCR → persist to Firestore index.
    Works fully offline (no GCS required). GCS upload attempted as bonus if available.
    """
    import re as _re
    file_bytes = await file.read()
    mime_type  = file.content_type or "application/pdf"
    safe_name  = _re.sub(r"[^\w.\-]", "_", file.filename or "upload")
    used_id    = doc_id or safe_name
    used_title = title or file.filename or "Uploaded Document"

    # ── 1. Save to local disk (always works) ─────────────────────────────────
    uploads_dir = os.path.join(os.path.dirname(__file__), "..", "uploads", "scanned-docs")
    os.makedirs(uploads_dir, exist_ok=True)
    local_path = os.path.join(uploads_dir, safe_name)
    with open(local_path, "wb") as fh:
        fh.write(file_bytes)
    local_uri = f"local://uploads/scanned-docs/{safe_name}"

    # ── 2. Try GCS (non-fatal if bucket missing) ──────────────────────────────
    gcs_uri = local_uri
    try:
        gcs_uri = upload_bytes(file_bytes, f"scanned-docs/{safe_name}", content_type=mime_type)
    except Exception:
        pass  # local file is the fallback

    # ── 3. OCR ────────────────────────────────────────────────────────────────
    ocr_result = process_document(file_bytes, mime_type)
    is_mock    = ocr_result.get("text", "").startswith("[Document AI Mock")
    text_preview = ocr_result.get("text", "")[:800]

    # ── 4. Persist metadata + text to Firestore so it shows up in the index ──
    db = get_db()
    doc_data = {
        "doc_id":       used_id,
        "title":        used_title,
        "doc_type":     "Uploaded Document",
        "source":       "Uploaded",
        "gcs_uri":      gcs_uri,
        "local_path":   local_path,
        "pages":        ocr_result.get("pages", 0),
        "confidence":   ocr_result.get("confidence", 0.0),
        "text_preview": text_preview,
        "is_mock_ocr":  is_mock,
        "uploaded_at":  datetime.now(timezone.utc).isoformat(),
        "file_size":    len(file_bytes),
        "mime_type":    mime_type,
    }
    try:
        db.collection("scanned_docs").document(used_id).set(doc_data)
    except Exception as e:
        print(f"[ScannedDocs] Firestore write failed: {e}", flush=True)

    return {
        "doc_id":       used_id,
        "title":        used_title,
        "gcs_uri":      gcs_uri,
        "local_uri":    local_uri,
        "pages":        ocr_result.get("pages", 0),
        "confidence":   ocr_result.get("confidence", 0.0),
        "entities":     ocr_result.get("entities", []),
        "text_preview": text_preview,
        "is_mock_ocr":  is_mock,
        "file_size":    len(file_bytes),
    }


@app.get("/api/storage/status")
async def get_storage_status():
    """Check GCS bucket availability and list top-level blobs."""
    accessible = bucket_exists()
    blobs = list_blobs(prefix="scanned-docs/") if accessible else []
    return {
        "bucket_accessible": accessible,
        "scanned_doc_count": len(blobs),
        "blobs": blobs[:20],
    }


# ── Permission-aware connectors (SharePoint + Drive) ─────────────────────────

@app.get("/api/connectors/status")
def api_connector_status():
    status = get_connector_status()
    # Add live count from Firestore scanned_docs
    try:
        db = get_db()
        uploaded = list(db.collection("scanned_docs").stream())
        status["vaanirx_docs"] = {
            "name": "VaaniRx Docs (Uploaded)",
            "doc_count": len(uploaded),
            "indexed_at": uploaded[-1].to_dict().get("uploaded_at", "") if uploaded else "",
            "connected": True,
            "mode": "live",
        }
    except Exception:
        status["vaanirx_docs"] = {"name": "VaaniRx Docs (Uploaded)", "doc_count": 0, "connected": False, "mode": "live"}
    return status


def _search_vaanirx_docs(query: str, top_k: int = 5) -> list[dict]:
    """Search real uploaded docs from Firestore scanned_docs collection."""
    try:
        db = get_db()
        docs = [d.to_dict() | {"_id": d.id} for d in db.collection("scanned_docs").stream()]
    except Exception:
        return []

    q = query.lower()
    scored = []
    for doc in docs:
        title = (doc.get("title") or doc.get("_id") or "").lower()
        text = (doc.get("text_preview") or "").lower()
        score = 0
        for token in q.split():
            if len(token) < 3:
                continue
            if token in title:
                score += 4
            if token in text:
                score += 2
        if score == 0:
            # fallback: any token overlap
            if any(token in title or token in text for token in q.split() if len(token) >= 2):
                score = 1

        scored.append((doc, score))

    scored.sort(key=lambda x: x[1], reverse=True)
    results = []
    for doc, score in scored[:top_k]:
        if score == 0:
            continue
        results.append({
            "id": doc.get("_id", doc.get("doc_id", "")),
            "title": doc.get("title") or doc.get("_id", "Untitled"),
            "type": "Uploaded Document",
            "source": "VaaniRx Docs",
            "language": "EN",
            "snippet": doc.get("text_preview") or "(No text preview available)",
            "permissions": ["admin", "qa_lead", "field_operator", "safety_officer", "medical_rep"],
            "file_size": doc.get("file_size"),
            "pages": doc.get("pages"),
            "uploaded_at": doc.get("uploaded_at", ""),
        })
    return results


@app.get("/api/connectors/search")
def api_connector_search(
    q: str = Query(..., description="Search query"),
    source: str = Query(default="all", description="all | sharepoint | drive | vaanirx"),
    role: str = Query(default="field_operator"),
):
    from .connectors import search_sharepoint, search_drive
    if source == "sharepoint":
        results = search_sharepoint(q, top_k=5, user_role=role)
    elif source == "drive":
        results = search_drive(q, top_k=5, user_role=role)
    elif source == "vaanirx":
        results = _search_vaanirx_docs(q, top_k=10)
    else:
        # Merge all three: mock SP + mock Drive + real Firestore uploads
        sp = search_sharepoint(q, top_k=4, user_role=role)
        gd = search_drive(q, top_k=4, user_role=role)
        vx = _search_vaanirx_docs(q, top_k=5)
        seen: set[str] = set()
        results = []
        for doc in vx + sp + gd:
            if doc["id"] not in seen:
                seen.add(doc["id"])
                results.append(doc)
        results = results[:10]
    return {"query": q, "source": source, "role": role, "count": len(results), "results": results}


# ── Central Governance ────────────────────────────────────────────────────────

@app.get("/api/governance/summary")
def api_governance_summary():
    return get_governance_summary()

@app.get("/api/governance/versions")
def api_governance_versions():
    return {"versions": get_agent_versions()}

@app.get("/api/governance/permissions")
def api_governance_permissions(role: str = Query(default="")):
    return get_permissions(role)

@app.get("/api/governance/usage")
def api_governance_usage():
    return get_usage_stats()


@app.get("/api/qa-digest")
def api_qa_digest():
    """
    Weekly QA Digest: top recurring questions and SOPs that need rewriting.
    Aggregates from Firestore sop_addenda + governance usage stats.
    """
    db = get_db()

    # Count pending vs approved addenda
    addenda = list(db.collection("sop_addenda").stream())
    pending  = [a.to_dict() for a in addenda if a.to_dict().get("status") == "PENDING_QA_REVIEW"]
    approved = [a.to_dict() for a in addenda if a.to_dict().get("status") == "APPROVED"]

    # Top 5 related SOPs by mention frequency
    from collections import Counter
    sop_counter = Counter(
        a.to_dict().get("related_sop", "Unspecified") for a in addenda
    )
    top_sops = [{"sop": sop, "mentions": count} for sop, count in sop_counter.most_common(5)]

    # MR visits this week
    mr_visits = list(db.collection("mr_visits").order_by(
        "created_at", direction="DESCENDING"
    ).limit(50).stream())
    total_doctors = sum(v.to_dict().get("doctors_met", 0) for v in mr_visits)
    total_samples = sum(v.to_dict().get("samples_given", 0) for v in mr_visits)
    total_complaints = sum(v.to_dict().get("complaints", 0) for v in mr_visits)

    usage = get_usage_stats()

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "period": "last_7_days",
        "sop_addenda": {
            "pending_review": len(pending),
            "approved": len(approved),
            "top_sops_needing_update": top_sops,
        },
        "mr_activity": {
            "visits_logged": len(mr_visits),
            "doctors_met": total_doctors,
            "samples_given": total_samples,
            "complaints": total_complaints,
        },
        "query_volume": usage,
    }


# ── Cloud Logging endpoint ────────────────────────────────────────────────────

@app.get("/api/logs/recent")
def get_recent_log_entries(limit: int = Query(default=30, le=50)):
    """Returns recent structured log entries from the in-memory buffer."""
    return {
        "cloud_logging_active": clog_ready(),
        "log_name": f"projects/{PROJECT_ID}/logs/vaanirx-gxp-events",
        "entries": get_recent_logs(limit),
    }


# ── Enterprise Systems endpoints ─────────────────────────────────────────────

@app.get("/api/enterprise/summary")
def get_enterprise_summary():
    return enterprise_summary()

# WMS / AlloyDB
@app.get("/api/enterprise/wms/holds")
def api_wms_holds(batch_id: str = Query(default="")):
    return {"holds": get_wms_holds(batch_id)}

@app.get("/api/enterprise/wms/inventory")
def api_wms_inventory(hub: str = Query(default="")):
    return {"inventory": get_wms_inventory(hub)}

class WmsHoldRequest(BaseModel):
    batch_id: str
    reason: str
    quantity: int = 0

@app.post("/api/enterprise/wms/holds")
def api_place_wms_hold(payload: WmsHoldRequest):
    return place_wms_hold(payload.batch_id, payload.reason, payload.quantity)

# Jira / ServiceNow
@app.get("/api/enterprise/tickets")
def api_get_tickets(system: str = Query(default=""), status: str = Query(default="")):
    return {"tickets": get_tickets(system, status)}

class TicketCreateRequest(BaseModel):
    system: str
    ticket_type: str
    summary: str
    priority: str = "MEDIUM"
    linked_id: str = ""

@app.post("/api/enterprise/tickets")
def api_create_ticket(payload: TicketCreateRequest):
    return create_ticket(payload.system, payload.ticket_type, payload.summary, payload.priority, payload.linked_id)

# Salesforce CRM
@app.get("/api/enterprise/crm")
def api_get_crm(rep_name: str = Query(default=""), record_type: str = Query(default="")):
    return {"records": get_crm_records(rep_name, record_type)}

class CrmRecordRequest(BaseModel):
    record_type: str
    rep_name: str
    product: str
    outcome: str
    region: str = ""

@app.post("/api/enterprise/crm")
def api_create_crm_record(payload: CrmRecordRequest):
    return create_crm_record(payload.record_type, payload.rep_name, payload.product, payload.outcome, payload.region)

# PV Case DB
@app.get("/api/enterprise/pv-cases")
def api_get_pv_cases(status: str = Query(default=""), product: str = Query(default="")):
    return {"cases": get_pv_cases(status, product)}

class PvCaseRequest(BaseModel):
    symptom: str
    product: str
    batch_id: str
    language: str = "Auto-detected"
    reporter: str = "VaaniRx"

@app.post("/api/enterprise/pv-cases")
def api_create_pv_case(payload: PvCaseRequest):
    return create_pv_case(payload.symptom, payload.product, payload.batch_id, payload.language, payload.reporter)


# ── MCP server routes ─────────────────────────────────────────────────────────
# Mount each FastMCP server as an ASGI sub-application so external MCP clients
# (ADK agent, Vertex AI Agent Engine, Cursor, etc.) can connect via SSE.

app.mount("/mcp/knowledge", knowledge_mcp.http_app())
app.mount("/mcp/gxp",       gxp_mcp.http_app())
app.mount("/mcp/safety",    safety_mcp.http_app())

# Serve React frontend in production (Cloud Run)
_FRONTEND_DIST = os.path.join(os.path.dirname(__file__), "..", "frontend_dist")
if os.path.isdir(_FRONTEND_DIST):
    app.mount("/assets", StaticFiles(directory=os.path.join(_FRONTEND_DIST, "assets")), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        # Serve real static files (JS, CSS, icons, audio worklets) directly
        candidate = os.path.join(_FRONTEND_DIST, full_path)
        if full_path and os.path.isfile(candidate):
            return FileResponse(candidate)
        # Everything else → SPA index.html
        return FileResponse(os.path.join(_FRONTEND_DIST, "index.html"))
