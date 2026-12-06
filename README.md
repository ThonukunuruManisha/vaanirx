# VaaniRx — End-to-End Architecture

**Version:** 1.0  
**Project:** VaaniRx Demo  
**Last Updated:** December 2026

---

## Overview

VaaniRx is a voice-first pharmaceutical inventory management system. An operator speaks into the browser microphone; the voice is streamed in real time to Gemini Live on Vertex AI, which understands the query, optionally calls backend tools (stock check, GxP action, knowledge search), and streams a spoken response back — all within a single persistent WebSocket session.

---

## High-Level Component Map

| Layer | Technology |
|---|---|
| Frontend | React + Vite (browser) |
| Backend | FastAPI + Uvicorn (Python) |
| Voice AI | Gemini Live 2.5 Flash Native Audio (Vertex AI) |
| Database | Cloud Firestore |
| Summaries | Gemini Flash cascade (flash-lite → 2.0-flash → 2.5-flash) |
| Embeddings | Vertex AI text-multilingual-embedding-002 |
| RAG | Vertex AI RAG Engine (optional) |
| Observability | BigQuery · Cloud Logging · Cloud Trace |
| Safety | Google Cloud Model Armor |
| Eventing | Cloud Pub/Sub |
| Documents | Cloud Storage + Document AI |
| Secrets | Secret Manager |

---

## Phase 1 — Session Initialisation (runs once on connect)

When the browser opens the WebSocket at `/ws`, the following sequence executes **before** the operator says a single word.

### 1.1 Receive SESSION_INIT

The frontend sends an initial JSON message:

```json
{
  "type": "SESSION_INIT",
  "operator_id": "OP-1001",
  "operator_role": "field_operator",
  "operator_name": "Ravi Kumar",
  "session_handle": "<resumption_handle_or_null>"
}
```

### 1.2 Build Inventory Snapshot

`_build_inventory_context()` performs a full scan of the **`inventory_batches`** Firestore collection and aggregates by hub city:

```
CURRENT INVENTORY SNAPSHOT (read at shift start):
  Chennai:    280 available, 40 on hold, 1 batch(es)
  Hyderabad:  120 available,  0 on hold, 1 batch(es)
  Madurai:    114 available,  0 on hold, 1 batch(es)
```

**Caching:** TTL-cached 2 minutes on the function object — no extra Firestore scan per reconnect.

### 1.3 Compose System Instruction

Three blocks concatenated into one `system_instruction` string:

1. **Operator identity** — name, role, ID
2. **GxP rules** — PIN flow, barge-in rules, role restrictions, language mirroring, 1–2 sentence response limit
3. **Inventory snapshot** — hub totals from Step 1.2

### 1.4 Register 8 Tools

| Tool | Purpose |
|---|---|
| `search_knowledge` | Semantic search over SOPs and pharmaceutical docs |
| `calc_excursion` | Temperature excursion impact calculation |
| `check_stock` | Live batch/inventory query from Firestore |
| `execute_gxp_action` | HOLD / DISPATCH / RESERVE / RELEASE_HOLD / RETURN_DISPATCH |
| `log_adverse_event` | Draft a pharmacovigilance PV case |
| `teach_vaanirx` | Add to the knowledge base |
| `log_mr_visit` | Log a medical representative field visit |
| `request_change_approval` | Submit a change request for QA review |

### 1.5 Connect to Gemini Live

```python
genai.Client(vertexai=True).aio.live.connect(
    model = "gemini-live-2.5-flash-native-audio",
    config = LiveConnectConfig(
        system_instruction  = <operator identity + GxP rules + inventory snapshot>,
        tools               = <8 tools above>,
        response_modalities = ["AUDIO"],
        session_resumption  = SessionResumptionConfig(handle?),
        output_audio_transcription = enabled,
        input_audio_transcription  = enabled,
        realtime_input_config = VAD (server-side, START_OF_ACTIVITY_INTERRUPTS)
    )
)
```

On success:
- `SESSION_READY` event sent to frontend
- `SESSION_START` logged to BigQuery + Cloud Logging

---

## Phase 2 — Live Turn Loop

Two async tasks run concurrently for the lifetime of the session.

### Task A — Frontend → Gemini (`handle_msg`)

| Message Type | Action |
|---|---|
| `AUDIO_STREAM_START` | Record turn start time (latency measurement) |
| `USER_AUDIO` | Base64-decode → send PCM 16 kHz blob via `send_realtime_input` |
| `AUDIO_STREAM_END` | Signal utterance complete |
| `USER_TEXT` | Safety check → language detect → prepend `RESPOND IN {LANG}:` → `send_client_content` |
| `INTERRUPT` | Emit `CLEAR_AUDIO` event to frontend |

**Safety check on USER_TEXT (two tiers):**
- Tier 1 — Local blocklist (regex, zero-latency): SQL injection, PII, obvious abuse
- Tier 2 — Google Cloud Model Armor API: full policy enforcement
- If blocked: `SAFETY_BLOCKED` event returned; nothing reaches Gemini

### Task B — Gemini → Frontend (`receive_from_gemini`)

| Gemini Response Field | Action |
|---|---|
| `response.tool_call` | Dispatch to `session_tools[name](**args)`, return via `send_tool_response` |
| `sc.model_turn.parts` (audio) | Base64-encode → `AUDIO_CHUNK` event to frontend |
| `sc.model_turn.parts` (text) | `AGENT_TEXT_CHUNK` event to frontend |
| `sc.output_transcription` | `AGENT_TRANSCRIPT` event; appended to `session_transcript[]` |
| `sc.input_transcription` | Detect language → `USER_TRANSCRIPT`; check stop words → `CLEAR_AUDIO` |
| `sc.interrupted` | `CLEAR_AUDIO` event (barge-in) |
| `sc.turn_complete` | `TURN_COMPLETE` event; reset per-turn counters |
| `session_resumption_update` | `SESSION_HANDLE_UPDATE`; save handle to Firestore `session_handles/{operator_id}` |

**Latency metric:** Time from first `AUDIO_STREAM_START` to first audio chunk from Gemini is measured, emitted as `LATENCY_METRIC`, and logged to BigQuery.

---

## Phase 3 — Tool Execution

When Gemini needs live data or must perform an action, it emits a `tool_call`. The server executes the tool synchronously and returns the result.

### `check_stock`
1. Query Firestore `inventory_batches` by batch_id / product / location
2. Return `available_qty`, `qty_on_hold`, `status`, `expiry_date`

### `search_knowledge`
1. `rag_search(query)` → Vertex AI RAG corpus (if `VERTEX_RAG_CORPUS` env var set)
2. Fallback: `embed_text(query)` → Vertex AI Embeddings API (768-dim) → cosine similarity ranking
3. Results TTL-cached 5 minutes

### `execute_gxp_action` — 4-Step GxP Flow

**Step 1 — PIN Verification**
- Read `users/{operator_id}` from Firestore
- bcrypt constant-time compare (PBKDF2-SHA256 for legacy)
- 4 fails → 15-min lockout; 5+ fails → 60-min lockout

**Step 2 — Role Check**
- `_require_role(actor_role, allowed_set)` — HTTP 403 if not permitted

**Step 3 — QA Approval Gate**
- `field_operator` / `medical_rep` / `safety_officer` → `PENDING_QA_APPROVAL`
- `qa_lead` / `admin` → execute immediately

**Step 4 — Firestore Transaction (if approved)**

| Write | Collection | Immutable? |
|---|---|---|
| Update batch quantities | `inventory_batches` | No |
| Record movement | `stock_movements` | Yes (append-only) |
| Audit entry | `audit_log` / `admin_audit_log` | Yes |
| User notification | `notifications` | No |
| Publish event | Pub/Sub `vaanirx-qa-alerts` | — |

After write: `GXP_ACTION_RESULT` event emitted to frontend.

### `log_adverse_event`
- Write to `pv_cases` (immutable)
- Publish to Pub/Sub `vaanirx-ae-reports` → downstream PV triage

### `request_change_approval`
- Write to `movement_requests`
- Publish to Pub/Sub `vaanirx-change-requests` → Jira / ServiceNow / Salesforce

---

## Phase 4 — Session End

Triggered by WebSocket disconnect or Gemini keepalive timeout.

1. **Auto shift summary** (if `session_transcript` is non-empty):
   - `generate_shift_summary(transcript, gxp_actions, language)`
   - Gemini Flash cascade: `gemini-2.5-flash-lite` → `gemini-2.0-flash` → `gemini-2.5-flash`
   - 10-minute TTL prompt cache (MD5-keyed) — identical sessions cost zero API calls
   - `max_output_tokens = 220`, last 20 turns, 300-char × 4-doc RAG context
   - Saved to Firestore `shift_summaries/latest`
2. Log `SESSION_END` → BigQuery + Cloud Logging

---

## Voice Turn — Step-by-Step Flow

```
Operator speaks
      │
      ▼
Browser MediaStream API
captures PCM 16 kHz audio chunks
      │
      ▼  base64  over WebSocket  USER_AUDIO messages
FastAPI /ws  →  session.send_realtime_input(PCM blob)
      │
      ▼
Gemini Live (server-side VAD)
detects speech boundaries automatically
      │
      ├── transcribes user speech
      │   → USER_TRANSCRIPT → frontend display
      │   → detect_language() → LANGUAGE_DETECTED
      │   → Log VOICE_QUERY → BigQuery
      │
      ├── understands intent
      │   (uses injected inventory snapshot + GxP rules in system prompt)
      │
      ├── needs live data?  YES → tool_call
      │       ├── check_stock        → Firestore read
      │       ├── search_knowledge   → RAG / Embeddings API
      │       ├── execute_gxp_action → PIN verify → Firestore write
      │       └── result returned to Gemini
      │
      └── generates spoken response (PCM 24 kHz)
          → AUDIO_CHUNK events → frontend
          → Browser AudioContext decodes + plays audio
          → AGENT_TRANSCRIPT → frontend display
          → TURN_COMPLETE → frontend resets UI
```

---

## Google Cloud Services Reference

| Service | Product | Used For | Active in Demo |
|---|---|---|---|
| Firestore | Cloud Firestore | Primary database (users, batches, audit, notifications) | Yes |
| Gemini Live | Vertex AI | Real-time voice assistant core | Yes |
| Gemini Flash | Vertex AI | Shift summary generation | Yes |
| Text Embeddings | Vertex AI | Semantic knowledge search | Yes |
| RAG Engine | Vertex AI | Managed SOP corpus retrieval | Optional (`VERTEX_RAG_CORPUS`) |
| Agent Engine | Vertex AI | Managed cloud agent runtime | Optional |
| Google ADK | Vertex AI | Formal LlmAgent definition + local CLI run | Optional |
| Cloud Storage | GCS | PDF/image staging for Document AI | Optional (`GCS_BUCKET`) |
| Document AI | Cloud AI | OCR for scanned SOPs and batch records | Optional (`DAI_PROCESSOR_ID`) |
| BigQuery | Analytics | KPI event logging for Looker dashboards | Optional (`BIGQUERY_DATASET`) |
| Cloud Pub/Sub | Messaging | Event fanout (QA alerts, PV reports, change requests) | Optional |
| Cloud Logging | Operations | Structured GxP compliance logs | Optional |
| Cloud Trace | Operations | Request latency tracing (OpenTelemetry) | Optional |
| Secret Manager | Security | API key and credential storage | Optional |
| Model Armor | Security | LLM prompt safety filter | Optional |

---

## Firestore Collections

| Collection | Purpose | Mutable? |
|---|---|---|
| `users` | Operator accounts, PIN hashes, lockout state | Yes |
| `inventory_batches` | Batch stock levels and status | Yes |
| `products` | Product catalogue | Yes |
| `locations` | Storage locations | Yes |
| `cities` | City codes | Yes |
| `notifications` | In-app alerts | Yes |
| `session_handles` | Gemini session resumption tokens | Yes |
| `shift_summaries` | Latest auto-generated shift summary | Yes |
| `movement_requests` | Pending QA approval requests | Yes |
| `scanned_docs` | Uploaded SOP/document metadata | Yes |
| `stock_movements` | Stock movement ledger | **IMMUTABLE** |
| `audit_log` | General GxP audit trail | **IMMUTABLE** |
| `admin_audit_log` | Admin actions (user create/edit/deactivate) | **IMMUTABLE** |
| `batch_history` | Batch creation and status history | **IMMUTABLE** |
| `deviations_qms` | Quality deviation records | **IMMUTABLE** |
| `pv_cases` | Pharmacovigilance adverse event cases | **IMMUTABLE** |
| `esignatures` | Electronic signature records | **IMMUTABLE** |

---

## Key Design Decisions

| Decision | Where | Why |
|---|---|---|
| Inventory injected into system prompt at connect | Phase 1 | Gemini answers stock questions instantly without a tool round-trip |
| 2-min cache on inventory scan | `_inv_cache` on function object | Avoid Firestore scan for every new WebSocket |
| Two concurrent async tasks | `gemini_task` + main loop | Audio send and receive must run in parallel without blocking |
| Session resumption handle in Firestore | `session_handles/{operator_id}` | Reconnects restore conversation context without re-sending full history |
| Shift summary on disconnect | Phase 4 | Auto-generated without operator doing anything |
| Tool calls are synchronous Python functions | `fn(**call.args)` | Simpler than async — Gemini waits for the result before generating audio |

---

*Source: `backend/main.py` · `backend/inventory_routes.py` · `backend/tools.py` · `backend/flash_summary.py` · `backend/embeddings.py` · `backend/rag.py` · `backend/safety.py`*


# VaaniRx — End-to-End Architecture Diagram

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│                           VaaniRx — End-to-End Architecture                          │
└──────────────────────────────────────────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────────────────────────────────┐
│  BROWSER  (React + Vite)                                                              │
│                                                                                       │
│  ┌────────────────┐  Login  ┌─────────────────────────────────────────────────────┐  │
│  │  Login Page    │────────▶│  CommandCenter  (main shell)                        │  │
│  │  PIN entry     │         │  ┌──────────┐ ┌─────────┐ ┌───────┐ ┌───────────┐  │  │
│  └────────────────┘         │  │Inventory │ │Batches  │ │  ROI  │ │  Admin    │  │  │
│         │                   │  │Hub Panel │ │Mgmt     │ │ Panel │ │  Panel    │  │  │
│         │ POST /api/login   │  └──────────┘ └─────────┘ └───────┘ └───────────┘  │  │
│         ▼                   │                                                      │  │
│  ┌────────────────┐         │  ┌──────────────────────────────────────────────┐   │  │
│  │  FastAPI       │         │  │  VoiceBar                                    │   │  │
│  │  /api/login    │         │  │  🎙️ [Start]  ───▶  MediaStream API           │   │  │
│  └────────────────┘         │  │               captures PCM audio 16kHz       │   │  │
│                             │  │               chunks → base64 → USER_AUDIO   │   │  │
│                             │  └──────────────────────────┬───────────────────┘   │  │
│                             └─────────────────────────────┼──────────────────────┘  │
└─────────────────────────────────────────────────────────── ┼ ───────────────────────┘
                                                             │  WebSocket  ws://
┌────────────────────────────────────────────────────────────┼───────────────────────────┐
│  FASTAPI SERVER  (Uvicorn)   /ws  websocket_endpoint       │                           │
│                                                            ▼                           │
│  PHASE 1 — SESSION INIT (runs once on connect)                                        │
│  ┌────────────────────────────────────────────────────────────────────────────────┐   │
│  │  1. Wait for SESSION_INIT message                                              │   │
│  │     { operator_id, operator_role, operator_name, session_handle? }             │   │
│  │                                                                                │   │
│  │  2. _build_inventory_context()  ───▶ Firestore: inventory_batches (full scan)  │   │
│  │     → aggregates available_qty + qty_on_hold per hub city                     │   │
│  │     → TTL-cached 2 min on function object                                     │   │
│  │     → returns "CURRENT INVENTORY SNAPSHOT:\n  Chennai: 280 avail…"            │   │
│  │                                                                                │   │
│  │  3. Build system_instruction =                                                 │   │
│  │       "Operator: {name} (role: {role}, id: {id})"                             │   │
│  │       + SYSTEM_INSTRUCTION  (GxP rules, PIN rules, barge-in rules)            │   │
│  │       + inventory_context snapshot                                             │   │
│  │                                                                                │   │
│  │  4. Register 8 tools: search_knowledge, calc_excursion, check_stock,          │   │
│  │     execute_gxp_action, log_adverse_event, teach_vaanirx,                     │   │
│  │     log_mr_visit, request_change_approval                                     │   │
│  │                                                                                │   │
│  │  5. genai.Client(vertexai=True).aio.live.connect(                             │   │
│  │       model="gemini-live-2.5-flash-native-audio",                             │   │
│  │       system_instruction, tools, session_resumption, VAD config               │   │
│  │     )   ─────────────────────────────────────────▶  Vertex AI Gemini Live    │   │
│  │                                                                                │   │
│  │  6. Send SESSION_READY → frontend                                              │   │
│  │  7. Log SESSION_START → BigQuery + Cloud Logging                              │   │
│  └────────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                       │
│  PHASE 2 — LIVE TURN LOOP (two concurrent async tasks)                                │
│                                                                                       │
│  ┌─────────────────────────────────────┐    ┌────────────────────────────────────┐   │
│  │  Task A: handle_msg()               │    │  Task B: receive_from_gemini()     │   │
│  │  (frontend → Gemini)                │    │  (Gemini → frontend)               │   │
│  │                                     │    │                                    │   │
│  │  USER_AUDIO msg                     │    │  response.tool_call?               │   │
│  │  → base64 decode                    │    │  → dispatch to session_tools[n]()  │   │
│  │  → session.send_realtime_input      │    │  → session.send_tool_response()    │   │
│  │    (PCM 16kHz blob)                 │    │                                    │   │
│  │                                     │    │  sc.model_turn.parts:              │   │
│  │  USER_TEXT msg                      │    │  → audio chunk? → AUDIO_CHUNK      │   │
│  │  → safety_check() [ModelArmor]      │    │  → text part?   → AGENT_TEXT_CHUNK │   │
│  │  → detect_language()                │    │                                    │   │
│  │  → "RESPOND IN {LANG}: {text}"      │    │  sc.output_transcription           │   │
│  │  → session.send_client_content      │    │  → AGENT_TRANSCRIPT event          │   │
│  │                                     │    │  → append to session_transcript[]  │   │
│  │  INTERRUPT msg                      │    │                                    │   │
│  │  → CLEAR_AUDIO event                │    │  sc.input_transcription            │   │
│  │                                     │    │  → detect_language()               │   │
│  │                                     │    │  → USER_TRANSCRIPT event           │   │
│  │                                     │    │  → has_stop_command()? → CLEAR_AUDIO│  │
│  │                                     │    │  → Log VOICE_QUERY → BigQuery      │   │
│  │                                     │    │                                    │   │
│  │                                     │    │  sc.turn_complete                  │   │
│  │                                     │    │  → TURN_COMPLETE event → frontend  │   │
│  │                                     │    │                                    │   │
│  │                                     │    │  session_resumption_update         │   │
│  │                                     │    │  → SESSION_HANDLE_UPDATE event     │   │
│  │                                     │    │  → save handle → Firestore         │   │
│  │                                     │    │    session_handles/{operator_id}   │   │
│  └─────────────────────────────────────┘    └────────────────────────────────────┘   │
│                                                                                       │
│  PHASE 3 — TOOL EXECUTION  (when Gemini decides to call a tool)                       │
│  ┌────────────────────────────────────────────────────────────────────────────────┐   │
│  │                                                                                │   │
│  │  search_knowledge(query)                                                       │   │
│  │    → rag_search()  ────▶  Vertex AI RAG corpus  (or local embedding fallback) │   │
│  │    → semantic_search()  ────▶  embed_text()  ────▶  Vertex AI Embeddings API  │   │
│  │    → returns top-k SOP/knowledge doc snippets                                 │   │
│  │                                                                                │   │
│  │  check_stock(batch_id?, product?, location?)                                   │   │
│  │    → Firestore: inventory_batches  (filtered query)                           │   │
│  │    → returns available_qty, qty_on_hold, status, expiry                       │   │
│  │                                                                                │   │
│  │  execute_gxp_action(action, batch_id, pin, qty, reason, destination?)         │   │
│  │    Step 1: verify PIN  ────▶  Firestore: users/{operator_id}                  │   │
│  │            bcrypt constant-time compare                                        │   │
│  │            4 fails → 15 min lockout,  5+ → 60 min                            │   │
│  │    Step 2: role check  (_require_role)                                         │   │
│  │    Step 3: QA approval needed?                                                 │   │
│  │            non-admin + non-qa_lead → status=PENDING_QA_APPROVAL               │   │
│  │            QA/admin → execute immediately                                      │   │
│  │    Step 4 (if approved):                                                       │   │
│  │            Firestore transaction on inventory_batches                          │   │
│  │            Write immutable record → stock_movements                            │   │
│  │            Write immutable record → audit_log / admin_audit_log                │   │
│  │            Write notification → notifications                                  │   │
│  │            Pub/Sub publish → vaanirx-qa-alerts                                │   │
│  │            Emit GXP_ACTION_RESULT event → frontend                             │   │
│  │                                                                                │   │
│  │  log_adverse_event(symptom, product, language)                                 │   │
│  │    → Write → pv_cases (immutable)                                             │   │
│  │    → Pub/Sub → vaanirx-ae-reports                                             │   │
│  │                                                                                │   │
│  │  calc_excursion(batch_id, actual_temp, duration_min)                           │   │
│  │    → Reads batch from Firestore, calculates impact                             │   │
│  │    → May trigger deviation log                                                 │   │
│  │                                                                                │   │
│  │  request_change_approval(change_type, details)                                 │   │
│  │    → Write → movement_requests                                                │   │
│  │    → Pub/Sub → vaanirx-change-requests                                        │   │
│  └────────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                       │
│  PHASE 4 — SESSION END  (WebSocket disconnect or Gemini keepalive timeout)            │
│  ┌────────────────────────────────────────────────────────────────────────────────┐   │
│  │  if session_transcript not empty:                                              │   │
│  │    generate_shift_summary(transcript, gxp_actions, language)                  │   │
│  │      → Gemini Flash cascade:  flash-lite → 2.0-flash → 2.5-flash              │   │
│  │      → 10-min TTL prompt cache (MD5 keyed)                                    │   │
│  │    → Write → Firestore: shift_summaries/latest                                │   │
│  │    Log SESSION_END → BigQuery + Cloud Logging                                  │   │
│  └────────────────────────────────────────────────────────────────────────────────┘   │
└───────────────────────────────────────────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────────────────────────────────┐
│  GOOGLE CLOUD  (always-on services)                                                   │
│                                                                                       │
│  ┌─────────────┐ ┌──────────────────────┐ ┌──────────────────┐ ┌────────────────┐   │
│  │  Firestore  │ │  Vertex AI           │ │  Cloud Logging   │ │  BigQuery      │   │
│  │             │ │  ┌────────────────┐  │ │  vaanirx-gxp-    │ │  KPI events    │   │
│  │  users      │ │  │ Gemini Live    │  │ │  events log      │ │  SESSION_START │   │
│  │  inventory_ │ │  │ 2.5-flash-     │  │ │                  │ │  VOICE_QUERY   │   │
│  │   batches   │ │  │ native-audio   │  │ └──────────────────┘ │  GXP_ACTION    │   │
│  │  products   │ │  └────────────────┘  │                      │  LATENCY       │   │
│  │  locations  │ │  ┌────────────────┐  │ ┌──────────────────┐ └────────────────┘   │
│  │  cities     │ │  │ Gemini Flash   │  │ │  Pub/Sub         │                      │
│  │  audit_log  │ │  │ (shift summary)│  │ │  qa-alerts       │ ┌────────────────┐   │
│  │  stock_     │ │  └────────────────┘  │ │  ae-reports      │ │  Secret Mgr    │   │
│  │   movements │ │  ┌────────────────┐  │ │  change-requests │ │  API keys      │   │
│  │  pv_cases   │ │  │ Embeddings API │  │ └──────────────────┘ └────────────────┘   │
│  │  shift_     │ │  │ multilingual   │  │                                            │
│  │   summaries │ │  │ -002           │  │ ┌──────────────────┐ ┌────────────────┐   │
│  │  session_   │ │  └────────────────┘  │ │  Document AI     │ │  Cloud Storage │   │
│  │   handles   │ │  ┌────────────────┐  │ │  OCR for SOPs    │ │  pharma-docs   │   │
│  │  notifs     │ │  │ RAG Engine     │  │ │  PDFs, COAs      │ │  bucket        │   │
│  └─────────────┘ │  │ (opt-in)       │  │ └──────────────────┘ └────────────────┘   │
│                  │  └────────────────┘  │                                            │
│                  └──────────────────────┘ ┌──────────────────┐ ┌────────────────┐   │
│                                           │  Model Armor     │ │  Cloud Trace   │   │
│                                           │  safety filter   │ │  latency spans │   │
│                                           └──────────────────┘ └────────────────┘   │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Voice Turn — Step-by-Step Flow

```
Operator speaks
      │
      ▼
Browser MediaStream API
captures PCM 16 kHz audio chunks
      │
      ▼  base64  over WebSocket  USER_AUDIO messages
FastAPI /ws  →  session.send_realtime_input(PCM blob)
      │
      ▼
Gemini Live (server-side VAD)
detects speech boundaries automatically
      │
      ├── transcribes user speech
      │   → USER_TRANSCRIPT → frontend display
      │   → detect_language() → LANGUAGE_DETECTED
      │   → Log VOICE_QUERY → BigQuery
      │
      ├── understands intent
      │   (uses injected inventory snapshot + GxP rules in system prompt)
      │
      ├── needs live data?  YES → tool_call
      │       ├── check_stock        → Firestore read
      │       ├── search_knowledge   → RAG / Embeddings API
      │       ├── execute_gxp_action → PIN verify → Firestore write
      │       └── result returned to Gemini
      │
      └── generates spoken response (PCM 24 kHz)
          → AUDIO_CHUNK events → frontend
          → Browser AudioContext decodes + plays audio
          → AGENT_TRANSCRIPT → frontend display
          → TURN_COMPLETE → frontend resets UI
```

---

## Key Design Decisions

| Decision | Where | Why |
|---|---|---|
| Inventory injected into system prompt at connect | Phase 1 | Gemini answers stock questions instantly without a tool round-trip |
| 2-min cache on inventory scan | `_inv_cache` on function object | Avoid Firestore scan for every new WebSocket |
| Two concurrent async tasks | `gemini_task` + main loop | Audio send and receive must run in parallel without blocking |
| Session resumption handle in Firestore | `session_handles/{operator_id}` | Reconnects restore conversation context without re-sending full history |
| Shift summary on disconnect | Phase 4 | Auto-generated without operator doing anything |
| Tool calls are synchronous Python functions | `fn(**call.args)` | Simpler than async — Gemini waits for the result before generating audio |

---

*Source: `backend/main.py` · `backend/inventory_routes.py` · `backend/tools.py` · `backend/flash_summary.py` · `backend/embeddings.py` · `backend/rag.py` · `backend/safety.py`*
