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
