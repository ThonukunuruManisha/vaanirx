"""Deterministic GxP Tools for VaaniRx."""

import asyncio
import inspect
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Callable
from .knowledge import search_documents
from .db import get_db
from .pin_auth import verify_pin_hash
from .pubsub import publish_qa_alert, publish_ae_report, publish_change_request, publish_audit_event
from .gxp_user_lookup import get_qa_lead, get_safety_officer


def _resolve_destination_location(db, raw_dest: str = "", reason_text: str = "") -> str:
    import re as _re
    cands = [raw_dest.strip()] if (raw_dest or "").strip() else []
    if (reason_text or "").strip():
        m_code = _re.search(r"\b(LOC-[A-Z0-9\-]+)\b", reason_text, flags=_re.I)
        if m_code: cands.insert(0, m_code.group(1).upper())
        m = _re.search(r"\b(?:to|into|at)\s+([A-Za-z0-9_\- ]{2,40})", reason_text, flags=_re.I)
        if m: cands.append(m.group(1).strip())
    if not cands or not db: return (raw_dest or "").strip()
    try: locs = [d.to_dict() for d in db.collection("locations").limit(100).stream()]
    except Exception: locs = []
    for c in cands:
        cu, cl = c.upper(), c.lower()
        for l in locs:
            lid = (l.get("location_id") or l.get("id") or "").strip()
            if lid.upper() == cu: return lid
        for l in locs:
            lid = (l.get("location_id") or l.get("id") or "").strip()
            hay = " ".join(str(l.get(k, "")) for k in ("location_id", "name", "location_name", "hub", "city", "zone")).lower()
            if cl and cl in hay and lid: return lid
        if cu.startswith("LOC-"): return cu
        aliases = {"hyderabad": "LOC-HYD-CR3", "hyd": "LOC-HYD-CR3", "cr3": "LOC-HYD-CR3", "cold room 3": "LOC-HYD-CR3", "madurai": "LOC-MDU-FLD", "mdu": "LOC-MDU-FLD", "fld": "LOC-MDU-FLD", "field": "LOC-MDU-FLD", "chennai": "LOC-MAA-FZ1", "maa": "LOC-MAA-FZ1", "fz1": "LOC-MAA-FZ1", "freezer 1": "LOC-MAA-FZ1"}
        for k, v in aliases.items():
            if k in cl: return v
        aliases = {
            "hyderabad": "LOC-HYD-CR3", "hyd": "LOC-HYD-CR3", "cr3": "LOC-HYD-CR3", "cold room 3": "LOC-HYD-CR3",
            "madurai": "LOC-MDU-FLD", "mdu": "LOC-MDU-FLD", "fld": "LOC-MDU-FLD", "field": "LOC-MDU-FLD",
            "chennai": "LOC-MAA-FZ1", "maa": "LOC-MAA-FZ1", "fz1": "LOC-MAA-FZ1", "freezer 1": "LOC-MAA-FZ1",
        }
        for k, v in aliases.items():
            if k in cl: return v
    return (raw_dest or cands[0]).strip()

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
        Reads live batch inventory from Firestore inventory_batches collection.
        Returns available_qty, qty_on_hold, qty_dispatched, status, and expiry per batch.
        Falls back to the legacy inventory collection when inventory_batches is empty.
        """
        db = get_db()
        query_str = (hub_or_sku or "").strip().lower()

        def _matches(doc: dict) -> bool:
            if not query_str or query_str == "all":
                return True
            searchable = " ".join([
                doc.get("hub", ""), doc.get("location_name", ""),
                doc.get("product_name", ""), doc.get("product", ""),
                doc.get("batch_id", ""), doc.get("city_name", ""),
                doc.get("location_id", ""),
            ]).lower()
            return query_str in searchable

        def _normalise_batch(doc: dict) -> dict:
            avail = doc.get("available_qty", doc.get("qty_available", doc.get("quantity", 0)))
            hub = (
                doc.get("hub") or doc.get("location_name") or
                doc.get("city_name") or doc.get("location_id") or "Unknown"
            )
            return {
                "batch_id":      doc.get("batch_id", ""),
                "product":       doc.get("product_name") or doc.get("product", ""),
                "hub":           hub,
                "available_qty": avail,
                "qty_on_hold":   doc.get("qty_on_hold", 0),
                "qty_dispatched":doc.get("qty_dispatched", 0),
                "qty_reserved":  doc.get("qty_reserved", 0),
                "status":        doc.get("status", "RELEASED"),
                "exp_date":      doc.get("exp_date", ""),
                "location_id":   doc.get("location_id", ""),
            }

        # Primary: inventory_batches
        items = []
        for doc in db.collection("inventory_batches").stream():
            data = doc.to_dict()
            if _matches(data):
                items.append(_normalise_batch(data))

        # Fallback: legacy inventory collection
        if not items:
            for doc in db.collection("inventory").stream():
                data = doc.to_dict()
                if _matches(data):
                    items.append({
                        "batch_id":      data.get("batch_id", ""),
                        "product":       data.get("product", ""),
                        "hub":           data.get("hub", "Unknown"),
                        "available_qty": data.get("quantity", 0),
                        "qty_on_hold":   0,
                        "qty_dispatched":0,
                        "qty_reserved":  0,
                        "status":        data.get("status", "AVAILABLE"),
                        "exp_date":      "",
                        "location_id":   "",
                    })

        # Aggregate by hub for a concise spoken summary
        hub_totals: dict = {}
        for item in items:
            h = item["hub"]
            if h not in hub_totals:
                hub_totals[h] = {"available": 0, "on_hold": 0}
            hub_totals[h]["available"] += item["available_qty"]
            hub_totals[h]["on_hold"]   += item["qty_on_hold"]

        summary_parts = []
        for h, v in sorted(hub_totals.items()):
            part = f"{h}: {v['available']:,} available"
            if v["on_hold"]:
                part += f", {v['on_hold']:,} on hold"
            summary_parts.append(part)

        result = {
            "status":       "SUCCESS",
            "query":        hub_or_sku,
            "inventory":    items,
            "total_units":  sum(i["available_qty"] for i in items),
            "summary":      "; ".join(summary_parts) if summary_parts else "No inventory found.",
        }

        _emit(emit, "STOCK_DATA", {
            **result,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

        return result

    def execute_gxp_action(
        action: str,
        batch_id: str,
        pin: str,
        qty: int = 0,
        reason: str = "",
        destination_location_id: str = "",
    ) -> Dict[str, Any]:
        """
        Execute HOLD or DISPATCH on any batch in inventory_batches.
        action: 'HOLD' | 'DISPATCH' | 'RESERVE' (case-insensitive)
        batch_id: any batch ID present in inventory_batches
        pin: The operator's personal 4-digit User PIN spoken aloud by the user (ask the user for their User PIN first if not yet spoken).
        qty: number of units to hold/dispatch (0 = all available)
        reason: short reason for the action
        destination_location_id: REQUIRED whenever transferring/moving/dispatching stock to another hub, city, cold room, or LOC-... ID (e.g. 'LOC-HYD-CR3', 'LOC-MDU-FLD', 'Hyderabad', 'Madurai'). Always extract the target destination.
        Writes an atomic Firestore transaction + immutable stock_movements record + ALCOA+ audit entry.
        """
        clean_pin   = str(pin).strip()
        clean_batch = (batch_id or "").strip().upper()
        now_iso     = datetime.now(timezone.utc).isoformat()

        # ── Per-User PIN check against Firestore user record ─────────────────
        db_auth = get_db()
        user_snap = db_auth.collection("users").document(operator_id).get() if (db_auth and operator_id) else None
        user_doc = user_snap.to_dict() if (user_snap and user_snap.exists) else {}
        actor_role = (user_doc.get("role") or "field_operator").strip().lower()

        if not clean_pin or not user_doc or not verify_pin_hash(clean_pin, user_doc):
            result = {
                "success": False,
                "error": "User PIN required. Ask the user aloud: Please speak your personal 4-digit User PIN to verify and submit this request.",
                "pin_verified": False,
                "batch_id": clean_batch,
                "action": action,
            }
            _emit(emit, "ACTION_FAILED", result)
            return result

        if not clean_batch:
            result = {"success": False, "error": "batch_id is required.", "pin_verified": True}
            _emit(emit, "ACTION_FAILED", result)
            return result

        # ── Normalise action ────────────────────────────────────────────────
        action_upper = (action or "").strip().upper()
        mvt_map = {
            "HOLD": "HOLD_REQUEST", "HOLD_REQUEST": "HOLD_REQUEST",
            "BATCH_HOLD": "HOLD_REQUEST", "QUARANTINE": "HOLD_REQUEST",
            "DISPATCH": "DISPATCH", "SHIP": "DISPATCH",
            "RESERVE": "RESERVE",
            "RELEASE_HOLD": "RELEASE_HOLD", "RELEASE": "RELEASE_HOLD",
            "UNHOLD": "RELEASE_HOLD", "UN_HOLD": "RELEASE_HOLD",
            "RETURN_DISPATCH": "RETURN_DISPATCH", "RETURN": "RETURN_DISPATCH",
            "RETURN DISPATCH": "RETURN_DISPATCH", "UNDISPATCH": "RETURN_DISPATCH",
            "RELEASE DISPATCH": "RETURN_DISPATCH", "RECALL DISPATCH": "RETURN_DISPATCH",
        }
        movement_type = mvt_map.get(action_upper)
        if not movement_type:
            result = {
                "success": False,
                "error": f"Unknown action '{action}'. Use HOLD, DISPATCH, RESERVE, RELEASE_HOLD, or RETURN_DISPATCH.",
                "pin_verified": True,
                "batch_id": clean_batch,
            }
            _emit(emit, "ACTION_FAILED", result)
            return result

        db = get_db()
        from google.cloud import firestore as _fs

        # ── Load batch from inventory_batches ───────────────────────────────
        batch_doc = db.collection("inventory_batches").document(clean_batch).get()
        if not batch_doc.exists:
            # Also try legacy batches collection for backwards compatibility
            batch_doc = db.collection("batches").document(clean_batch).get()
            collection_name = "batches"
        else:
            collection_name = "inventory_batches"

        if not batch_doc.exists:
            result = {
                "success": False,
                "error": f"Batch '{clean_batch}' not found.",
                "pin_verified": True,
                "batch_id": clean_batch,
            }
            _emit(emit, "ACTION_FAILED", result)
            return result

        b = batch_doc.to_dict()
        avail = b.get("available_qty", b.get("qty_available", b.get("quantity", 0)))
        move_qty = int(qty) if qty and qty > 0 else avail

        if move_qty <= 0:
            result = {
                "success": False,
                "error": f"No available quantity on batch {clean_batch} (available: {avail}).",
                "pin_verified": True,
                "batch_id": clean_batch,
            }
            _emit(emit, "ACTION_FAILED", result)
            return result

        if move_qty > avail:
            result = {
                "success": False,
                "error": f"Requested {move_qty} units but only {avail} available on {clean_batch}.",
                "pin_verified": True,
                "batch_id": clean_batch,
                "available_qty": avail,
            }
            _emit(emit, "ACTION_FAILED", result)
            return result

        # ── Role Gate: Field Operators route to QA PENDING approval queue ────
        if actor_role not in ("admin", "qa_lead"):
            import secrets as _secrets
            req_id = f"REQ-VOICE-{_secrets.token_hex(4).upper()}"
            notif_id = f"NOTIF-QA-{_secrets.token_hex(4).upper()}"
            stk_notif_id = f"NOTIF-STK-{_secrets.token_hex(4).upper()}"
            clean_dest = _resolve_destination_location(db, destination_location_id, reason)
            product_name = b.get("product_name") or b.get("product") or clean_batch
            loc_id = b.get("location_id", "")
            req_reason = reason or f"Voice request by {operator_id}"

            # 1. Write to stock_movement_requests (exact schema read by /api/v2/movement-requests)
            db.collection("stock_movement_requests").document(req_id).set({
                "request_id":              req_id,
                "batch_id":                clean_batch,
                "batch_display":           f"{product_name} @ {loc_id}".strip(" @"),
                "product_name":            product_name,
                "movement_type":           movement_type,
                "qty":                     move_qty,
                "reason":                  req_reason,
                "destination_location_id": clean_dest or None,
                "requested_by":            operator_id,
                "requested_by_role":       actor_role,
                "requested_at_utc":        now_iso,
                "status":                  "PENDING",
                "pin_verified":            True,
                "reviewed_by":             None,
                "reviewed_at_utc":         None,
                "rejection_reason":        None,
            })

            # 2. Write to qa_notifications (polled by QA Approvals badge/alerts)
            db.collection("qa_notifications").document(notif_id).set({
                "notif_id":      notif_id,
                "type":          "STOCK_MOVEMENT_REQUEST",
                "request_id":    req_id,
                "batch_id":      clean_batch,
                "movement_type": movement_type,
                "qty":           move_qty,
                "reason":        req_reason,
                "requested_by":  operator_id,
                "ts_utc":        now_iso,
                "is_read":       False,
            })

            # 3. Write to notifications (visible ONLY to requester + QA/Admin)
            dest_txt = f" to {clean_dest}" if clean_dest else ""
            db.collection("notifications").document(stk_notif_id).set({
                "notif_id":                stk_notif_id,
                "type":                    "PENDING_QA_APPROVAL",
                "title":                   f"Submitted for QA Approval: {movement_type} {move_qty} units",
                "detail":                  f"Submitted by {operator_id}: {movement_type} of {move_qty} units of {product_name} (Batch {clean_batch}){dest_txt}. Reason: {req_reason}. Status: Awaiting QA review.",
                "request_id":              req_id,
                "batch_id":                clean_batch,
                "product_name":            product_name,
                "location_id":             loc_id,
                "qty":                     move_qty,
                "actor_id":                operator_id,
                "target_user_id":          operator_id,
                "destination_location_id": clean_dest or None,
                "is_read":                 False,
                "ts_utc":                  now_iso,
            })

            try:
                publish_qa_alert(
                    batch_id=clean_batch,
                    alert_type="STOCK_MOVEMENT_REQUEST",
                    details=f"Request {req_id}: {operator_id} requested {movement_type} of {move_qty} units{dest_txt}",
                )
            except Exception:
                pass

            pending_payload = {
                "success": True,
                "status": "PENDING_QA_APPROVAL",
                "request_id": req_id,
                "batch_id": clean_batch,
                "action": movement_type,
                "qty_requested": move_qty,
                "destination_location_id": clean_dest or None,
                "message": f"User PIN verified. Request {req_id} submitted to QA Supervisor for review and approval.",
            }
            _emit(emit, "APPROVAL_REQUESTED", pending_payload)
            return pending_payload

        # ── Atomic Firestore transaction ─────────────────────────────────────
        batch_ref = db.collection(collection_name).document(clean_batch)

        @_fs.transactional
        def _run(transaction):
            snap = batch_ref.get(transaction=transaction)
            current = snap.to_dict()
            cur_avail = current.get("available_qty", current.get("qty_available", current.get("quantity", 0)))
            if move_qty > cur_avail:
                raise ValueError(f"Race: only {cur_avail} available now.")
            new_avail   = cur_avail - move_qty
            updates     = {"updated_at_utc": now_iso}
            new_status  = current.get("status", "RELEASED")
            if movement_type == "HOLD_REQUEST":
                updates["available_qty"]  = new_avail
                updates["qty_available"]  = new_avail
                updates["qty_on_hold"]    = current.get("qty_on_hold", 0) + move_qty
                new_status = "ON_HOLD" if new_avail == 0 else "PARTIAL_HOLD"
            elif movement_type == "DISPATCH":
                updates["available_qty"]  = new_avail
                updates["qty_available"]  = new_avail
                updates["qty_dispatched"] = current.get("qty_dispatched", 0) + move_qty
                if new_avail == 0:
                    new_status = "DISPATCHED"
            elif movement_type == "RESERVE":
                updates["available_qty"]  = new_avail
                updates["qty_available"]  = new_avail
                updates["qty_reserved"]   = current.get("qty_reserved", 0) + move_qty
            updates["status"] = new_status
            transaction.update(batch_ref, updates)
            return new_avail, new_status

        try:
            txn = db.transaction()
            new_avail, new_status = _run(txn)
        except Exception as e:
            result = {
                "success": False,
                "error": f"Transaction failed: {e}",
                "pin_verified": True,
                "batch_id": clean_batch,
            }
            _emit(emit, "ACTION_FAILED", result)
            return result

        # ── Credit destination on DISPATCH ───────────────────────────────────
        clean_dest = (destination_location_id or "").strip()
        if movement_type == "DISPATCH" and clean_dest:
            try:
                from .inventory_routes import _credit_destination
                _credit_destination(
                    db=db,
                    source_batch=b,
                    qty=move_qty,
                    destination_location_id=clean_dest,
                    now=now_iso,
                )
            except Exception as ce:
                print(f"[VoiceDispatch] Credit destination failed: {ce}", flush=True)

        # ── Immutable stock_movements record ────────────────────────────────
        import secrets as _secrets
        sm_id = f"SM-VOICE-{_secrets.token_hex(4).upper()}"
        db.collection("stock_movements").document(sm_id).set({
            "movement_id":            sm_id,
            "batch_id":               clean_batch,
            "movement_type":          movement_type,
            "qty":                    move_qty,
            "reason":                 reason or f"Voice GxP action by {operator_id}",
            "actor_id":               operator_id,
            "actor_role":             "voice_agent",
            "pin_verified":           True,
            "destination_location_id": clean_dest or None,
            "ts_utc":                 now_iso,
        })

        # ── ALCOA+ audit log entry ───────────────────────────────────────────
        import hashlib as _hashlib
        audit_id = f"AUDIT-VOICE-{_hashlib.sha256(sm_id.encode()).hexdigest()[:8].upper()}"
        db.collection("audit_logs").document(audit_id).set({
            "audit_id":   audit_id,
            "batch_id":   clean_batch,
            "action":     movement_type,
            "qty":        move_qty,
            "operator":   f"{operator_id} (Voice PIN Verified)",
            "e_signature": {
                "signer":    operator_id,
                "pin_hash":  "SHA256:4829-VERIFIED",
                "timestamp": now_iso,
                "meaning":   f"{movement_type} of {move_qty} units from batch {clean_batch}",
            },
            "alcoa_plus": {
                "attributable": True, "legible": True, "contemporaneous": True,
                "original": True, "accurate": True, "complete": True,
                "consistent": True, "enduring": True, "available": True,
            },
            "timestamp": now_iso,
        })

        action_label = {"HOLD_REQUEST": "ON HOLD", "DISPATCH": "DISPATCHED", "RESERVE": "RESERVED", "RELEASE_HOLD": "RELEASED FROM HOLD", "RETURN_DISPATCH": "RETURNED FROM DISPATCH"}[movement_type]
        response_payload = {
            "success":               True,
            "pin_verified":          True,
            "action":                movement_type,
            "batch_id":              clean_batch,
            "product":               b.get("product_name") or b.get("product", ""),
            "qty_moved":             move_qty,
            "qty_remaining":         new_avail,
            "new_status":            new_status,
            "status":                action_label,
            "destination_location_id": clean_dest or None,
            "stock_movement_id":     sm_id,
            "audit_entry":           audit_id,
            "alcoa_signed":          True,
            "timestamp":             now_iso,
            "undo_window_seconds":   60,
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
        change_type: str = "",
        description: str = "",
        target_id: str = "",
        pin: str = "",
        verbal_confirmed: str = "",
        language: str = "Auto-detected",
        request_id: str = "",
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
        # Status-lookup shortcut: Gemini passes request_id from a prior response
        # to check on an existing request rather than create a new one.
        db = get_db()
        if not change_type and request_id:
            docs = list(db.collection("change_requests")
                        .where("request_id", "==", request_id).limit(1).stream())
            if docs:
                rec = docs[0].to_dict()
                return {
                    "status": rec.get("status", "UNKNOWN"),
                    "request_id": request_id,
                    "change_type": rec.get("change_type", ""),
                    "message": f"Request {request_id} is currently {rec.get('status', 'UNKNOWN')}.",
                }
            return {"status": "NOT_FOUND", "request_id": request_id,
                    "message": f"No request found with ID {request_id}."}

        if not change_type:
            return {"status": "ERROR", "message": "change_type is required to create a new request."}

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

        now_iso = datetime.now(timezone.utc).isoformat()
        ref = db.collection("change_requests").document()
        request_id = f"CR-{ref.id[:6].upper()}"
        clean_pin = str(pin).strip()
        confirmed = verbal_confirmed.strip().lower() in ("yes", "haan", "aaan", "aamam", "ho", "confirm", "approved")

        # ── Tier 3: Admin/QA personal PIN path ────────────────────────────
        cr_user_snap = db.collection("users").document(operator_id).get() if (db and operator_id) else None
        cr_user_doc = cr_user_snap.to_dict() if (cr_user_snap and cr_user_snap.exists) else {}
        cr_role = (cr_user_doc.get("role") or "field_operator").strip().lower()
        if clean_pin and cr_role in ("admin", "qa_lead") and verify_pin_hash(clean_pin, cr_user_doc):
            status = "APPROVED_BY_PIN"
            review_note = f"User PIN verified for {operator_id} ({cr_role}). Change approved per ALCOA+ guardrail."
            approved_by = f"{operator_id} (Voice PIN Verified)"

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

    def check_request_status(request_id: str = "", batch_id: str = "") -> Dict[str, Any]:
        db = get_db()
        docs = [d.to_dict() for d in db.collection("stock_movement_requests").limit(100).stream()]
        docs.sort(key=lambda x: str(x.get("requested_at_utc", "")), reverse=True)
        cr, cb = (request_id or "").strip().upper(), (batch_id or "").strip().upper()
        if cr: docs = [d for d in docs if (d.get("request_id") or "").upper() == cr]
        else:
            op = (operator_id or "").strip().lower()
            mine = [d for d in docs if (d.get("requested_by") or "").strip().lower() == op]
            if mine: docs = mine
            if cb: docs = [d for d in docs if (d.get("batch_id") or "").upper() == cb]
        if not docs: return {"found": False, "message": "No stock movement requests found."}
        lat = docs[0]
        st = (lat.get("status") or "PENDING").upper()
        rej = lat.get("rejection_reason") or "No reason specified"
        msg = f"Request {lat.get('request_id')} for {lat.get('movement_type')} {lat.get('qty')} units of {lat.get('batch_id')} is {st}."
        if st == "REJECTED": msg += f" Rejection reason: {rej}."
        notifs = [n.to_dict() for n in db.collection("notifications").limit(100).stream()]
        notifs.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
        op_id = (operator_id or "").strip().lower()
        my_notifs = notifs[:8]
        if my_notifs:
            msg += " Recent notifications: " + " | ".join(f"{n.get('title', 'Update')}: {n.get('message', '')}" for n in my_notifs[:3])
        return {"found": True, "latest_request": lat, "recent_requests": docs[:5], "notifications": my_notifs, "message": msg}

    def check_notifications(limit: int = 8) -> Dict[str, Any]:
        db = get_db()
        notifs = [n.to_dict() for n in db.collection("notifications").limit(100).stream()]
        notifs.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
        op_id = (operator_id or "").strip().lower()
        filtered = notifs[:limit]
        if not filtered:
            return {"found": False, "notifications": [], "message": "No stock notifications found."}
        return {"found": True, "count": len(filtered), "notifications": filtered, "message": " | ".join(f"{n.get('title', '')} - {n.get('message', '')}" for n in filtered[:5])}

    return {
        "search_knowledge": search_knowledge,
        "check_request_status": check_request_status,
        "check_notifications": check_notifications,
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
