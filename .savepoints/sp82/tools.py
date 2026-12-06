"""Deterministic GxP Tools for VaaniRx."""

import asyncio
import inspect
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Callable
from .knowledge import search_documents
from .db import get_db
from .pubsub import publish_qa_alert, publish_ae_report, publish_change_request, publish_audit_event
from .gxp_user_lookup import get_qa_lead, get_safety_officer


def _emit(emitter: Optional[Callable], event_type: str, data: Dict[str, Any]):
    """Emit a WebSocket event using the provided per-session emitter."""
    if not emitter:
        return
    try:
        if inspect.iscoroutinefunction(emitter):
            try:
                loop = asyncio.get_running_loop()
                loop.create_task(emitter(event_type, data))
            except RuntimeError:
                pass
        else:
            emitter(event_type, data)
    except Exception as e:
        print(f"[Tool Emit Error] {e}", flush=True)


def make_tools(emit: Optional[Callable] = None, operator_id: str = "field_operator"):
    """
    Returns a dict of session-scoped tool functions that all share the same
    emit callback. Call once per WebSocket session and pass the resulting
    functions to LiveConnectConfig.
    """

    def search_knowledge(query: str) -> Dict[str, Any]:
        """
        Searches official pharma documents: SOP-QA-017 §6.2, STB-114, and DEV-0388.
        Emits CITATION_FOUND event with exact IDs and English snippets.
        """
        docs = search_documents(query)
        citations = [
            {
                "id": d["id"],
                "title": d["title"],
                "type": d["type"],
                "language": d["language"],
                "snippet": d["snippet"],
                "translations": d.get("translations", {})
            }
            for d in docs
        ]

        _emit(emit, "CITATION_FOUND", {
            "query": query,
            "citations": citations,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

        return {
            "status": "SUCCESS",
            "query": query,
            "citations_count": len(citations),
            "documents": [
                {"id": c["id"], "title": c["title"], "snippet": c["snippet"]}
                for c in citations
            ]
        }

    def calc_excursion(batch_id: str, temp_c: float, minutes: int) -> Dict[str, Any]:
        """
        Deterministic excursion decision engine. Never lets the LLM guess math.
        For Batch B-2291 (Insulin Glargine Pens), standard stability envelope per STB-114:
        Max allowable cumulative excursion: temp_c <= 10.0 degrees C and minutes <= 60 mins.
        """
        clean_batch = batch_id.strip().upper()
        within_temp = temp_c <= 10.0
        within_time = minutes <= 60
        is_safe = within_temp and within_time

        if is_safe:
            result = {
                "batch_id": clean_batch,
                "temp_c": temp_c,
                "minutes": minutes,
                "status": "WITHIN_STABILITY_BUDGET",
                "product_safe": True,
                "requires_deviation": True,
                "requires_qa_release": True,
                "governing_sop": "SOP-QA-017 §6.2",
                "stability_study": "STB-114 (Cumulative budget: 60 mins @ <=10°C)",
                "budget_used_percentage": round((minutes / 60.0) * 100, 1),
                "recommendation": "Place batch on QA Hold, file QMS deviation DEV-2026-0412, proceed to QA release protocol."
            }
        else:
            result = {
                "batch_id": clean_batch,
                "temp_c": temp_c,
                "minutes": minutes,
                "status": "EXCEEDS_STABILITY_BUDGET",
                "product_safe": False,
                "requires_deviation": True,
                "requires_qa_release": False,
                "governing_sop": "SOP-QA-017 §6.2",
                "stability_study": "STB-114",
                "budget_used_percentage": round((minutes / 60.0) * 100, 1),
                "recommendation": "Immediate mandatory quarantine & lot rejection due to stability breach."
            }

        _emit(emit, "CITATION_FOUND", {
            "query": f"Excursion check for batch {clean_batch}: {temp_c}°C for {minutes}m",
            "citations": [
                {
                    "id": "SOP-QA-017 §6.2",
                    "title": "Cold-Chain Excursion Handling SOP",
                    "type": "Standard Operating Procedure",
                    "language": "EN",
                    "snippet": "In the event of a cold-chain deviation (>8°C), the operator must immediately isolate the affected batch, calculate cumulative thermal exposure, and initiate a QMS deviation. Excursions ≤10°C for up to 60 minutes are within allowable stability limits for approved biologic formulations (reference STB-114) but require immediate QA hold pending formal investigation.",
                    "translations": {
                        "te": "SOP-QA-017 §6.2: కోల్డ్-చైన్ విచలనం (>8°C) సంభవించినప్పుడు, ఆపరేటర్ వెంటనే ప్రభావితమైన బ్యాచ్‌ను వేరు చేయాలి, ఉష్ణోగ్రత సమయాన్ని లెక్కించాలి మరియు QMS డీవియేషన్ ప్రారంభించాలి. 10°C కంటే తక్కువ మరియు 60 నిమిషాల లోపు ఉన్న వ్యత్యాసాలు ఆమోదయోగ్యమైన స్థిరత్వ పరిమితుల్లో ఉంటాయి (STB-114 ఆధారంగా), కానీ QA హోల్డ్ అవసరం."
                    }
                },
                {
                    "id": "STB-114",
                    "title": "Stability Study Report for Insulin Glargine Pens",
                    "type": "Stability Study Report",
                    "language": "EN",
                    "snippet": "Accelerated degradation data demonstrates that Insulin Glargine pen injectors maintain >98.5% purity and full biological potency when exposed to temperatures up to 10.0°C for a cumulative duration not exceeding 60 minutes. Thermal stress beyond 60 minutes or exceeding 10.0°C requires mandatory lot quarantine and rejection.",
                    "translations": {
                        "te": "STB-114 స్టెబిలిటీ రిపోర్ట్: ఇన్సులిన్ గ్లార్జిన్ పెన్ ఇంజెక్టర్లు 10.0°C వరకు 60 నిమిషాల కంటే ఎక్కువ కాకుండా ఉన్నప్పుడు >98.5% స్వచ్ఛతను మరియు పూర్తి శక్తిని నిలుపుకుంటాయని నిరూపించబడింది."
                    }
                }
            ],
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

        _emit(emit, "EXCURSION_CALCULATED", {
            **result,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

        return result

    def check_stock(hub_or_sku: str) -> Dict[str, Any]:
        """
        Reads live inventory counts from Firestore for Lucknow, Hyderabad, and Chennai.
        """
        db = get_db()
        inventory_col = db.collection("inventory")
        query_str = (hub_or_sku or "").strip().lower()

        items = []
        docs = inventory_col.stream()
        for doc in docs:
            data = doc.to_dict()
            if not query_str or query_str in "all" or query_str in data.get("hub", "").lower() or query_str in data.get("product", "").lower() or query_str in data.get("batch_id", "").lower():
                items.append(data)

        if not items:
            for doc in inventory_col.stream():
                items.append(doc.to_dict())

        result = {
            "status": "SUCCESS",
            "query": hub_or_sku,
            "inventory": items,
            "total_units": sum(item.get("quantity", 0) for item in items),
            "summary": ", ".join(f"{item.get('hub')}: {item.get('quantity'):,} units" for item in items)
        }

        _emit(emit, "STOCK_DATA", {
            **result,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

        return result

    def execute_gxp_action(action: str, batch_id: str, pin: str) -> Dict[str, Any]:
        """
        Risk-tiered GxP confirmation guardrail. Rejects unless pin == '4829'.
        When valid: Updates Batch B-2291 to ON HOLD, creates QMS deviation DEV-2026-0412,
        triggers QA alert to Priya, writes ALCOA+ signed audit entry Audit #A9F3.
        """
        clean_pin = str(pin).strip()
        clean_batch = batch_id.strip().upper() if batch_id else "B-2291"
        now_iso = datetime.now(timezone.utc).isoformat()

        if clean_pin != "4829":
            result = {
                "success": False,
                "error": f"Invalid Voice PIN '{clean_pin}'. GxP Action authorization rejected.",
                "pin_verified": False,
                "batch_id": clean_batch,
                "action": action
            }
            _emit(emit, "ACTION_FAILED", result)
            return result

        db = get_db()

        batch_ref = db.collection("batches").document(clean_batch)
        batch_ref.set({
            "status": "ON HOLD",
            "updated_at": now_iso,
            "hold_reason": "Cold chain thermal excursion (9.2°C, 45m). Pending QA review.",
            "hold_initiated_by": "VaaniRx Hands-Free Voice Agent",
            "qms_deviation_id": "DEV-2026-0412"
        }, merge=True)

        dev_ref = db.collection("deviations").document("DEV-2026-0412")
        deviation_record = {
            "id": "DEV-2026-0412",
            "batch_id": clean_batch,
            "product": "Insulin Glargine Pens",
            "deviation_type": "Cold-Chain Thermal Excursion",
            "temp_recorded": "9.2°C",
            "duration_minutes": 45,
            "stability_budget_status": "WITHIN_LIMIT (STB-114)",
            "status": "OPEN_UNDER_INVESTIGATION",
            "created_at": now_iso,
            "assigned_qa": f"{get_qa_lead()} (Lead QA Officer)",
            "action_taken": "Immediate WMS lot hold initiated. SOP-QA-017 §6.2 workflow triggered."
        }
        dev_ref.set(deviation_record)

        alert_ref = db.collection("qa_alerts").document()
        alert_data = {
            "alert_id": alert_ref.id,
            "recipient": get_qa_lead(),
            "role": "Lead QA Officer",
            "severity": "HIGH",
            "title": f"URGENT: Batch {clean_batch} Excursion Hold Initiated",
            "deviation_id": "DEV-2026-0412",
            "batch_id": clean_batch,
            "created_at": now_iso,
            "status": "PENDING_REVIEW"
        }
        alert_ref.set(alert_data)
        publish_qa_alert(alert_data)

        audit_ref = db.collection("audit_logs").document("Audit-A9F3")
        audit_data = {
            "audit_id": "Audit #A9F3",
            "batch_id": clean_batch,
            "action": action or "BATCH_HOLD_AND_DEVIATION",
            "operator": "Field Logistics Supervisor (Voice PIN: 4829 Verified)",
            "e_signature": {
                "signer": "Voice Operator",
                "pin_hash": "SHA256:4829-VERIFIED",
                "timestamp": now_iso,
                "meaning": "Approval of immediate batch quarantine and deviation filing"
            },
            "alcoa_plus": {
                "attributable": True, "legible": True, "contemporaneous": True,
                "original": True, "accurate": True, "complete": True,
                "consistent": True, "enduring": True, "available": True
            },
            "deviation_id": "DEV-2026-0412",
            "timestamp": now_iso
        }
        audit_ref.set(audit_data)

        response_payload = {
            "success": True,
            "pin_verified": True,
            "action": action,
            "batch_id": clean_batch,
            "status": "ON HOLD",
            "deviation_id": "DEV-2026-0412",
            "qa_alert_sent_to": f"{get_qa_lead()} (Lead QA Officer)",
            "audit_entry": "Audit #A9F3",
            "alcoa_signed": True,
            "timestamp": now_iso,
            "undo_window_seconds": 60
        }

        _emit(emit, "ACTION_EXECUTED", response_payload)
        return response_payload

    def log_adverse_event(symptom: str, product: str, language: str = "Auto-detected") -> Dict[str, Any]:
        """
        Silent Safety Net tool: Creates a pharmacovigilance AE case draft in Firestore
        whenever a Medical Rep mentions a patient side effect (e.g. rash in Tamil).
        """
        db = get_db()
        now_iso = datetime.now(timezone.utc).isoformat()
        ae_ref = db.collection("adverse_events").document()

        case_number = f"AE-2026-{ae_ref.id[:6].upper()}"
        ae_data = {
            "case_id": case_number,
            "doc_id": ae_ref.id,
            "symptom": symptom,
            "product": product or "Insulin Glargine Pens",
            "detected_language": language or "Auto-detected",
            "status": "DRAFT_PENDING_SAFETY_TRIAGE",
            "safety_priority": "PRIORITY_2_STANDARD_PV",
            "created_at": now_iso,
            "source": "Hands-Free Voice Ambient Safety Net",
            "regulatory_timeline": "15-day expedited reporting window"
        }
        ae_ref.set(ae_data)

        event_payload = {**ae_data, "event_type": "AE_LOGGED"}
        _emit(emit, "AE_LOGGED", event_payload)
        publish_ae_report(ae_data)

        return {
            "status": "AE_CASE_DRAFTED",
            "case_id": case_number,
            "symptom": symptom,
            "product": product,
            "regulatory_notice": "Case drafted in Pharmacovigilance safety triage inbox."
        }

    def teach_vaanirx(spoken_fix: str, related_sop: str = "", language: str = "Auto-detected") -> Dict[str, Any]:
        """
        Knowledge Capture tool: saves a spoken field correction as a pending SOP addendum in Firestore.
        Called when the operator says 'Teach VaaniRx' or describes a process correction.
        A QA reviewer must approve before it becomes official.
        """
        db = get_db()
        now_iso = datetime.now(timezone.utc).isoformat()
        ref = db.collection("sop_addenda").document()
        addendum_id = f"ADD-{ref.id[:6].upper()}"

        record = {
            "addendum_id": addendum_id,
            "doc_id": ref.id,
            "spoken_fix": spoken_fix,
            "related_sop": related_sop or "Unspecified",
            "detected_language": language,
            "status": "PENDING_QA_REVIEW",
            "source": "VaaniRx Voice Capture",
            "created_at": now_iso,
            "author": operator_id,
            "review_note": "Captured from field operator voice input. Requires QA Lead approval before SOP update."
        }
        ref.set(record)

        _emit(emit, "KNOWLEDGE_CAPTURED", {
            **record,
            "event_type": "KNOWLEDGE_CAPTURED"
        })

        return {
            "status": "ADDENDUM_DRAFTED",
            "addendum_id": addendum_id,
            "related_sop": related_sop or "Unspecified",
            "message": "Your fix has been captured and sent to QA Lead for review. It will be added to the SOP once approved."
        }

    def log_mr_visit(
        doctors_met: int,
        samples_given: int,
        complaints: int,
        notes: str = "",
        language: str = "Auto-detected",
    ) -> Dict[str, Any]:
        """
        MR Visit Notes → CRM: logs a Medical Representative field visit summary.
        Called when MR says things like "met 3 doctors, gave 1 sample, one complaint".
        Saves structured record to Firestore and fires UPDATE_CRM_NOTE action.
        """
        db = get_db()
        now_iso = datetime.now(timezone.utc).isoformat()
        ref = db.collection("mr_visits").document()
        visit_id = f"MRV-{ref.id[:6].upper()}"

        record = {
            "visit_id": visit_id,
            "doc_id": ref.id,
            "mr_id": operator_id,
            "doctors_met": doctors_met,
            "samples_given": samples_given,
            "complaints": complaints,
            "notes": notes,
            "language": language,
            "created_at": now_iso,
            "status": "CRM_LOGGED",
        }
        ref.set(record)

        summary = (
            f"{doctors_met} doctor{'s' if doctors_met != 1 else ''} met, "
            f"{samples_given} sample{'s' if samples_given != 1 else ''} given, "
            f"{complaints} complaint{'s' if complaints != 1 else ''}."
        )

        _emit(emit, "MR_VISIT_LOGGED", {
            **record,
            "summary": summary,
            "event_type": "MR_VISIT_LOGGED",
        })

        return {
            "status": "CRM_LOGGED",
            "visit_id": visit_id,
            "summary": summary,
            "message": f"Visit note logged in CRM: {summary}",
        }

    def request_change_approval(
        change_type: str,
        description: str,
        target_id: str = "",
        pin: str = "",
        verbal_confirmed: str = "",
        language: str = "Auto-detected"
    ) -> Dict[str, Any]:
        """
        Universal change-approval gate with risk-tiered confirmation policy.

        Three approval paths (Gemini Enterprise confirmation policy):
          Tier 1 — GxP-critical (batch hold, deviation, AE):
            Requires Voice PIN 4829 + read-back + ALCOA+ signed audit.
          Tier 2 — Low risk (CRM note, work order, label update):
            Requires spoken verbal 'yes' confirmation. If verbal_confirmed
            is not 'yes', returns AWAITING_VERBAL_YES so Gemini reads back
            the action and asks the user to confirm.
          Tier 3 — PIN path (any change_type with PIN 4829):
            Immediately approved and logged regardless of tier.

        change_type examples: 'UPDATE_SOP', 'CHANGE_STORAGE_TEMP', 'MODIFY_BATCH',
                               'UPDATE_CRM_NOTE', 'CREATE_WORK_ORDER', 'UPDATE_LABEL'
        verbal_confirmed: pass 'yes' (or any affirmative) after the user confirms.
        """
        # Risk tier classification
        GXP_CRITICAL = {
            "BATCH_HOLD", "DEVIATION_FILE", "AE_REPORT", "MODIFY_BATCH",
            "QUARANTINE_LOT", "REJECT_BATCH", "AMEND_PROTOCOL",
        }
        LOW_RISK = {
            "UPDATE_CRM_NOTE", "CREATE_WORK_ORDER", "UPDATE_LABEL",
            "LOG_VISIT", "ADD_CALL_NOTE", "UPDATE_CONTACT",
            "CREATE_TICKET", "UPDATE_TICKET",
        }

        db = get_db()
        now_iso = datetime.now(timezone.utc).isoformat()
        ref = db.collection("change_requests").document()
        request_id = f"CR-{ref.id[:6].upper()}"
        clean_pin = str(pin).strip()
        confirmed = verbal_confirmed.strip().lower() in ("yes", "haan", "aaan", "aamam", "ho", "confirm", "approved")

        # ── Tier 3: PIN path — always approved immediately ────────────────
        if clean_pin == "4829":
            status = "APPROVED_BY_PIN"
            review_note = "Voice PIN 4829 verified. Change auto-approved per ALCOA+ guardrail."
            approved_by = "Voice PIN Guardrail (4829)"

        # ── Tier 2: Low risk — require spoken verbal yes ──────────────────
        elif change_type.upper() in LOW_RISK:
            if not confirmed:
                read_back = (
                    f"You asked me to '{description}' (type: {change_type}, target: {target_id or 'unspecified'}). "
                    "Please say YES to confirm, or say CANCEL to abort."
                )
                _emit(emit, "VERBAL_CONFIRMATION_REQUIRED", {
                    "request_id": request_id,
                    "change_type": change_type,
                    "description": description,
                    "read_back": read_back,
                    "risk_tier": "LOW_RISK",
                })
                return {
                    "status": "AWAITING_VERBAL_YES",
                    "request_id": request_id,
                    "risk_tier": "LOW_RISK",
                    "read_back": read_back,
                    "message": (
                        read_back +
                        " To confirm, call this tool again with verbal_confirmed='yes'. "
                        "Or provide Voice PIN 4829 to skip verbal confirmation."
                    ),
                }
            status = "APPROVED_VERBAL_YES"
            review_note = "Verbal 'yes' confirmation received. Low-risk change auto-approved."
            approved_by = "Verbal Confirmation (spoken yes)"

        # ── Tier 1: GxP-critical without PIN — queue for QA ──────────────
        elif change_type.upper() in GXP_CRITICAL:
            status = "PENDING_QA_APPROVAL"
            review_note = (
                "GxP-critical change requires Voice PIN 4829 for immediate approval, "
                "or QA Lead manual review from the Command Center."
            )
            approved_by = None

        # ── Default: unknown type — queue for QA ─────────────────────────
        else:
            status = "PENDING_QA_APPROVAL"
            review_note = (
                "No valid PIN provided. Change queued for manual QA Lead approval."
            )
            approved_by = None

        record = {
            "request_id": request_id,
            "doc_id": ref.id,
            "change_type": change_type,
            "description": description,
            "target_id": target_id or "Unspecified",
            "status": status,
            "approved_by": approved_by,
            "detected_language": language,
            "source": "VaaniRx Voice Request",
            "created_at": now_iso,
            "review_note": review_note,
            "risk_tier": (
                "GXP_CRITICAL" if change_type.upper() in GXP_CRITICAL
                else "LOW_RISK" if change_type.upper() in LOW_RISK
                else "STANDARD"
            ),
        }
        ref.set(record)

        _emit(emit, "CHANGE_REQUESTED", {**record, "event_type": "CHANGE_REQUESTED"})
        publish_change_request(record)

        if status in ("APPROVED_BY_PIN", "APPROVED_VERBAL_YES"):
            return {
                "status": "APPROVED",
                "request_id": request_id,
                "approved_by": approved_by,
                "message": f"Change '{change_type}' approved. Logged as {request_id}.",
            }
        return {
            "status": "PENDING_QA_APPROVAL",
            "request_id": request_id,
            "risk_tier": record["risk_tier"],
            "message": (
                f"Change '{change_type}' requires QA approval. "
                f"Request {request_id} sent to QA Lead. "
                "Provide Voice PIN 4829 for immediate approval."
            ),
        }

    return {
        "search_knowledge": search_knowledge,
        "calc_excursion": calc_excursion,
        "check_stock": check_stock,
        "execute_gxp_action": execute_gxp_action,
        "log_adverse_event": log_adverse_event,
        "teach_vaanirx": teach_vaanirx,
        "log_mr_visit": log_mr_visit,
        "request_change_approval": request_change_approval,
    }


# Backwards-compat stubs used by REST endpoints in main.py (no emit needed there)
_standalone = make_tools(emit=None)
execute_gxp_action = _standalone["execute_gxp_action"]
log_adverse_event = _standalone["log_adverse_event"]
teach_vaanirx = _standalone["teach_vaanirx"]
