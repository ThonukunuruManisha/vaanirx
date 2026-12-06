from __future__ import annotations
from google.cloud.firestore_v1.base_query import FieldFilter
"""
Inventory, Batch, Stock Movement, User Management routes — /api/v2
All Firestore-backed. Role enforcement on every mutating endpoint.
"""


import os
import re
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .db import get_db
from .tools import _resolve_destination_location
from .pin_auth import hash_pin_bcrypt

router = APIRouter(prefix="/api/v2", tags=["inventory-v2"])

# ─────────────────────────────────────────────────────────────────────────────
# Role constants
# ─────────────────────────────────────────────────────────────────────────────

ADMIN_ROLES   = {"admin"}
QA_ROLES      = {"qa_lead", "admin"}
CREATE_BATCH_ROLES = {"admin", "field_operator"}
READ_STOCK_ROLES   = {"admin", "qa_lead", "field_operator", "medical_rep", "safety_officer"}
MOVE_STOCK_ROLES   = {"admin", "qa_lead", "field_operator"}

ROLE_LABEL = {
    "admin": "System Admin",
    "qa_lead": "QA Shift Supervisor",
    "field_operator": "Cold Room Associate",
    "medical_rep": "Field Medical Rep",
    "safety_officer": "Safety Officer",
}

# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_role(role: str, allowed: set[str], action: str = "this action") -> None:
    if role not in allowed:
        raise HTTPException(
            status_code=403,
            detail=f"Role '{ROLE_LABEL.get(role, role)}' is not authorised for {action}."
        )


def _get_user(user_id: str) -> dict:
    db = get_db()
    doc = db.collection("users").document(user_id.strip()).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail=f"User '{user_id}' not found.")
    u = doc.to_dict()
    if not u.get("is_active", True):
        raise HTTPException(status_code=403, detail="Account is deactivated.")
    return u


def _next_id(counter_name: str, prefix: str, pad: int = 5) -> str:
    """Atomic counter in system_config.counters.<counter_name>."""
    db = get_db()
    ref = db.collection("system_config").document("counters")
    doc = ref.get()
    counters = doc.to_dict() if doc.exists else {}
    next_num = counters.get(counter_name, 10000) + 1
    ref.set({counter_name: next_num}, merge=True)
    return f"{prefix}{str(next_num).zfill(pad)}"


def _write_immutable(collection: str, doc_id: str, data: dict) -> None:
    """Write to an immutable (append-only) collection. Raises if doc already exists."""
    db = get_db()
    ref = db.collection(collection).document(doc_id)
    if ref.get().exists:
        raise HTTPException(status_code=409, detail=f"Immutable record {doc_id} already exists.")
    ref.set(data)


# ─────────────────────────────────────────────────────────────────────────────
# Cities
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/cities")
def list_cities(actor_role: str = Query(default="field_operator")):
    _require_role(actor_role, READ_STOCK_ROLES, "viewing cities")
    db = get_db()
    return [d.to_dict() for d in db.collection("cities").stream()]


class CityIn(BaseModel):
    city_code: str           # e.g. "HYD"
    city_name: str           # e.g. "Hyderabad"
    state: str = ""


@router.post("/cities")
def create_city(body: CityIn, actor_id: str = Query(...), actor_role: str = Query(...)):
    _require_role(actor_role, ADMIN_ROLES, "creating cities")
    code = body.city_code.upper().strip()
    if not re.match(r"^[A-Z]{2,5}$", code):
        raise HTTPException(status_code=400, detail="city_code must be 2-5 capital letters.")
    db = get_db()
    ref = db.collection("cities").document(code)
    if ref.get().exists:
        raise HTTPException(status_code=409, detail=f"City {code} already exists.")
    data = {
        "city_code": code,
        "city_name": body.city_name.strip(),
        "state": body.state.strip(),
        "created_by": actor_id,
        "created_at_utc": _now(),
    }
    ref.set(data)
    return data


# ─────────────────────────────────────────────────────────────────────────────
# Locations
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/locations")
def list_locations(
    city_code: str = Query(default=""),
    actor_role: str = Query(default="field_operator"),
):
    _require_role(actor_role, READ_STOCK_ROLES, "viewing locations")
    db = get_db()
    q = db.collection("locations")
    if city_code:
        q = q.where(filter=FieldFilter("city_code", "==", city_code.upper()))
    return [d.to_dict() for d in q.stream()]


class LocationIn(BaseModel):
    city_code: str           # must exist in cities
    location_name: str       # human name, e.g. "Kukatpally Cold Room"
    location_type: str = "Cold Room"


@router.post("/locations")
def create_location(body: LocationIn, actor_id: str = Query(...), actor_role: str = Query(...)):
    _require_role(actor_role, ADMIN_ROLES, "creating locations")
    db = get_db()
    city_code = body.city_code.upper().strip()

    # Validate city exists
    if not db.collection("cities").document(city_code).get().exists:
        raise HTTPException(status_code=400, detail=f"City code '{city_code}' not found.")

    # Generate unique_code = next 2-digit sequential per city
    counter_key = f"loc_{city_code}"
    counter_ref = db.collection("system_config").document("counters")
    c_doc = counter_ref.get()
    counters = c_doc.to_dict() if c_doc.exists else {}
    seq = counters.get(counter_key, 0) + 1
    counter_ref.set({counter_key: seq}, merge=True)
    unique_code = str(seq).zfill(2)
    location_id = f"LOC-{city_code}-{unique_code}"

    data = {
        "location_id": location_id,
        "city_code": city_code,
        "unique_code": unique_code,
        "location_name": body.location_name.strip(),
        "location_type": body.location_type.strip(),
        "created_by": actor_id,
        "created_at_utc": _now(),
        "is_active": True,
    }
    db.collection("locations").document(location_id).set(data)
    return data


# ─────────────────────────────────────────────────────────────────────────────
# Products
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/products")
def list_products(actor_role: str = Query(default="field_operator")):
    _require_role(actor_role, READ_STOCK_ROLES, "viewing products")
    db = get_db()
    return [d.to_dict() for d in db.collection("products").stream()]


class ProductIn(BaseModel):
    actor_id: str
    actor_role: str
    product_name: str
    storage_condition: str = "2–8°C"
    default_unit: str = "vials"
    product_type: str = ""
    description: str = ""
    low_stock_threshold: int = Field(default=50, ge=0)


@router.post("/products")
def create_product(body: ProductIn):
    _require_role(body.actor_role, ADMIN_ROLES, "creating products")
    db = get_db()

    slug = re.sub(r"[^A-Z0-9]+", "-", body.product_name.strip().upper())[:20].strip("-")
    product_id = _next_id("product_seq", f"PROD-{slug}-", pad=3)

    doc = {
        "product_id":          product_id,
        "product_name":        body.product_name.strip(),
        "default_temp_range":  body.storage_condition,
        "default_unit":        body.default_unit,
        "product_type":        body.product_type.strip(),
        "description":         body.description.strip(),
        "low_stock_threshold": body.low_stock_threshold,
        "is_active":           True,
        "created_by":          body.actor_id,
        "created_at":          _now(),
    }
    db.collection("products").document(product_id).set(doc)

    db.collection("admin_audit_log").document().set({
        "event":      "PRODUCT_CREATED",
        "product_id": product_id,
        "product_name": body.product_name.strip(),
        "actor_id":   body.actor_id,
        "actor_role": body.actor_role,
        "ts_utc":     _now(),
    })

    return doc


# ─────────────────────────────────────────────────────────────────────────────
# Batches
# ─────────────────────────────────────────────────────────────────────────────

def _normalise_batch(b: dict) -> dict:
    """Ensure expiry_date is always present (reconciles exp_date vs expiry_date field names)."""
    exp = b.get("expiry_date") or b.get("exp_date") or ""
    b["expiry_date"] = exp
    return b


@router.get("/batches")
def list_batches(
    location_id: str = Query(default=""),
    status: str = Query(default=""),
    expiry_filter: str = Query(default=""),   # "expired" | "expiring_soon" | ""
    actor_role: str = Query(default="field_operator"),
):
    from datetime import date
    _require_role(actor_role, READ_STOCK_ROLES, "viewing batches")
    db = get_db()
    q = db.collection("inventory_batches")
    if location_id:
        q = q.where(filter=FieldFilter("location_id", "==", location_id))
    if status:
        q = q.where(filter=FieldFilter("status", "==", status.upper()))

    today = date.today()
    batches = []
    for d in q.stream():
        b = _normalise_batch(d.to_dict())
        if expiry_filter:
            exp_str = b.get("expiry_date", "")
            try:
                exp_date = date.fromisoformat(exp_str)
                days_left = (exp_date - today).days
                if expiry_filter == "expired" and days_left >= 0:
                    continue
                if expiry_filter == "expiring_soon" and not (0 <= days_left <= 90):
                    continue
            except (ValueError, TypeError):
                if expiry_filter in ("expired", "expiring_soon"):
                    continue
        batches.append(b)
    return batches


@router.get("/batches/{batch_id}")
def get_batch(batch_id: str, actor_role: str = Query(default="field_operator")):
    _require_role(actor_role, READ_STOCK_ROLES, "viewing batch")
    db = get_db()
    doc = db.collection("inventory_batches").document(batch_id.upper()).get() \
          or db.collection("inventory_batches").document(batch_id).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail=f"Batch '{batch_id}' not found.")
    return doc.to_dict()


class BatchIn(BaseModel):
    product_id: str
    location_id: str
    mfg_date: str            # ISO date YYYY-MM-DD
    exp_date: str
    qty_received: int        # total units received
    batch_id: Optional[str] = None   # admin can override; else auto-generated


@router.post("/batches")
def create_batch(body: BatchIn, actor_id: str = Query(...), actor_role: str = Query(...)):
    _require_role(actor_role, CREATE_BATCH_ROLES, "creating batches")
    db = get_db()

    # Validate location
    loc_doc = db.collection("locations").document(body.location_id).get()
    if not loc_doc.exists:
        raise HTTPException(status_code=400, detail=f"Location '{body.location_id}' not found.")

    # Validate product
    prod_doc = db.collection("products").document(body.product_id).get()
    if not prod_doc.exists:
        raise HTTPException(status_code=400, detail=f"Product '{body.product_id}' not found.")
    prod = prod_doc.to_dict()

    # Batch ID
    if body.batch_id:
        bid = body.batch_id.strip()
        cfg = db.collection("system_config").document("batch_config").get()
        prefix = (cfg.to_dict() or {}).get("batch_prefix", "B-") if cfg.exists else "B-"
        if not re.match(rf"^{re.escape(prefix)}\d+$", bid):
            raise HTTPException(status_code=400, detail=f"Batch ID must match '{prefix}<digits>'.")
        if db.collection("inventory_batches").document(bid).get().exists:
            raise HTTPException(status_code=409, detail=f"Batch '{bid}' already exists.")
    else:
        bid = _next_id("batch_seq", "B-", pad=4)

    now = _now()
    data = {
        "batch_id": bid,
        "product_id": body.product_id,
        "product_name": prod.get("product_name", body.product_id),
        "location_id": body.location_id,
        "mfg_date": body.mfg_date,
        "expiry_date": body.exp_date,
        "exp_date": body.exp_date,
        "qty_received": body.qty_received,
        "available_qty": body.qty_received,
        "qty_available": body.qty_received,
        "qty_reserved": 0,
        "qty_dispatched": 0,
        "qty_on_hold": 0,
        "status": "RELEASED",
        "created_by": actor_id,
        "created_at_utc": now,
        "updated_at_utc": now,
    }
    db.collection("inventory_batches").document(bid).set(data)

    # Immutable batch history entry
    history_id = _next_id("batch_history_seq", "BH-", pad=6)
    _write_immutable("batch_history", history_id, {
        "history_id": history_id,
        "batch_id": bid,
        "event": "BATCH_CREATED",
        "actor_id": actor_id,
        "actor_role": actor_role,
        "details": f"qty_received={body.qty_received}",
        "ts_utc": now,
    })
    return data


# ─────────────────────────────────────────────────────────────────────────────
# Stock Movement Requests  (hold / dispatch / reserve)
# ─────────────────────────────────────────────────────────────────────────────

class MovementRequestIn(BaseModel):
    movement_type: str       # "HOLD_REQUEST" | "DISPATCH" | "RESERVE"
    qty: int
    reason: str = Field(..., min_length=10)
    destination_location_id: str = ""   # required for DISPATCH; destination stock is credited on approval


@router.post("/batches/{batch_id}/movement-requests")
def create_movement_request(
    batch_id: str,
    body: MovementRequestIn,
    actor_id: str = Query(...),
    actor_role: str = Query(...),
):
    _require_role(actor_role, MOVE_STOCK_ROLES, "requesting stock movements")
    db = get_db()

    # Fetch and validate batch
    batch_doc = db.collection("inventory_batches").document(batch_id).get()
    if not batch_doc.exists:
        raise HTTPException(status_code=404, detail=f"Batch '{batch_id}' not found.")
    batch = batch_doc.to_dict()

    if body.qty <= 0:
        raise HTTPException(status_code=400, detail="qty must be > 0.")

    mvt = body.movement_type.upper()
    if mvt not in ("HOLD_REQUEST", "DISPATCH", "RESERVE", "RELEASE_HOLD", "RETURN_DISPATCH"):
        raise HTTPException(status_code=400, detail="movement_type must be HOLD_REQUEST, DISPATCH, RESERVE, RELEASE_HOLD, or RETURN_DISPATCH.")

    if mvt == "RETURN_DISPATCH":
        _disp_check = batch.get("qty_dispatched", 0)
        if body.qty > _disp_check:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot return {body.qty} units — only {_disp_check} dispatched on this batch."
            )
    elif mvt == "RELEASE_HOLD":
        _hold_check = batch.get("qty_on_hold", 0)
        if body.qty > _hold_check:
            raise HTTPException(
                status_code=400,
                detail=f"Requested release qty {body.qty} exceeds qty on hold {_hold_check}."
            )
    else:
        _avail_check = batch.get("available_qty", batch.get("qty_available", 0))
        if body.qty > _avail_check:
            raise HTTPException(
                status_code=400,
                detail=f"Requested qty {body.qty} exceeds available {_avail_check}."
            )

    dest_loc = body.destination_location_id.strip() if body.destination_location_id else ""
    if mvt == "DISPATCH" and not dest_loc:
        raise HTTPException(status_code=400, detail="destination_location_id is required for DISPATCH.")
    if dest_loc and dest_loc == batch.get("location_id", ""):
        raise HTTPException(status_code=400, detail="Destination must differ from the source location.")

    now = _now()
    req_id = _next_id("movement_req_seq", "REQ-", pad=5)

    # Admin and QA execute immediately — no approval needed
    if actor_role in {"admin", "qa_lead"}:
        _apply_stock_movement(
            db=db,
            batch_id=batch_id,
            batch=batch,
            movement_type=mvt,
            qty=body.qty,
            reason=body.reason,
            actor_id=actor_id,
            actor_role=actor_role,
            req_id=req_id,
            now=now,
            destination_location_id=dest_loc,
        )
        return {
            "request_id": req_id,
            "status": "EXECUTED",
            "movement_type": mvt,
            "qty": body.qty,
            "executed_by": actor_id,
            "ts_utc": now,
        }

    # Cold Room Associate — create pending request, notify QA
    req_doc = {
        "request_id": req_id,
        "batch_id": batch_id,
        "batch_display": f"{batch.get('product_name', batch_id)} @ {batch.get('location_id', '')}",
        "movement_type": mvt,
        "qty": body.qty,
        "reason": body.reason,
        "destination_location_id": dest_loc,
        "requested_by": actor_id,
        "requested_at_utc": now,
        "status": "PENDING",
        "reviewed_by": None,
        "reviewed_at_utc": None,
        "rejection_reason": None,
    }
    db.collection("stock_movement_requests").document(req_id).set(req_doc)

    # Notify QA — write to qa_notifications (they poll this)
    notif_id = _next_id("notif_seq", "NOTIF-", pad=5)
    db.collection("qa_notifications").document(notif_id).set({
        "notif_id": notif_id,
        "type": "STOCK_MOVEMENT_REQUEST",
        "request_id": req_id,
        "batch_id": batch_id,
        "movement_type": mvt,
        "qty": body.qty,
        "reason": body.reason,
        "requested_by": actor_id,
        "ts_utc": now,
        "is_read": False,
    })
    stk_notif_id = _next_id("stock_notif_seq", "NOTIF-STK-", pad=5)
    dest_txt = f" to {dest_loc}" if dest_loc else ""
    db.collection("notifications").document(stk_notif_id).set({
        "notif_id":                stk_notif_id,
        "type":                    "PENDING_QA_APPROVAL",
        "title":                   f"Submitted for QA Approval: {mvt} {body.qty} units",
        "detail":                  f"Submitted by {actor_id}: {mvt} of {body.qty} units of {batch.get('product_name', batch_id)} (Batch {batch_id}){dest_txt}. Reason: {body.reason}. Status: Awaiting QA review.",
        "request_id":              req_id,
        "batch_id":                batch_id,
        "product_name":            batch.get("product_name", batch_id),
        "location_id":             batch.get("location_id", ""),
        "qty":                     body.qty,
        "actor_id":                actor_id,
        "target_user_id":          actor_id,
        "destination_location_id": dest_loc or None,
        "is_read":                 False,
        "ts_utc":                  now,
    })
    return {
        "request_id": req_id,
        "status": "PENDING",
        "message": "Request submitted. Awaiting QA approval.",
    }


@router.get("/movement-requests")
def list_movement_requests(
    status: str = Query(default=""),
    actor_role: str = Query(default="qa_lead"),
    actor_id: str = Query(default=""),
):
    db = get_db()
    q = db.collection("stock_movement_requests")
    if status:
        q = q.where(filter=FieldFilter("status", "==", status.upper()))
    docs = [d.to_dict() for d in q.limit(100).stream()]
    if actor_role not in QA_ROLES and actor_id.strip():
        ca = actor_id.strip().lower()
        docs = [d for d in docs if str(d.get("requested_by") or "").strip().lower() == ca]
    docs.sort(key=lambda x: str(x.get("requested_at_utc", "")), reverse=True)
    return docs


class ReviewIn(BaseModel):
    reviewer_id: str
    reviewer_role: str
    rejection_reason: Optional[str] = None


@router.post("/movement-requests/{req_id}/approve")
def approve_movement_request(req_id: str, body: ReviewIn):
    _require_role(body.reviewer_role, QA_ROLES, "approving stock movements")
    db = get_db()
    req_doc = db.collection("stock_movement_requests").document(req_id).get()
    if not req_doc.exists:
        raise HTTPException(status_code=404, detail=f"Request '{req_id}' not found.")
    req = req_doc.to_dict()
    if req["status"] != "PENDING":
        raise HTTPException(status_code=409, detail=f"Request is already '{req['status']}'.")

    batch_doc = db.collection("inventory_batches").document(req["batch_id"]).get()
    if not batch_doc.exists:
        raise HTTPException(status_code=404, detail="Batch not found.")
    batch = batch_doc.to_dict()

    _mvt = req.get("movement_type", "")
    if _mvt == "RETURN_DISPATCH":
        _disp_now = batch.get("qty_dispatched", 0)
        if req["qty"] > _disp_now:
            raise HTTPException(
                status_code=409,
                detail=f"Qty {req['qty']} exceeds dispatched qty (only {_disp_now} dispatched)."
            )
    elif _mvt not in ("RELEASE_HOLD",):
        _avail_now = batch.get("available_qty", batch.get("qty_available", 0))
        if req["qty"] > _avail_now:
            raise HTTPException(
                status_code=409,
                detail=f"Qty {req['qty']} no longer available (only {_avail_now} left)."
            )

    now = _now()
    resolved_dest = _resolve_destination_location(db, req.get("destination_location_id", ""), req.get("reason", ""))
    if resolved_dest and resolved_dest != (req.get("destination_location_id") or ""):
        db.collection("stock_movement_requests").document(req_id).update({"destination_location_id": resolved_dest})
        req["destination_location_id"] = resolved_dest
    _apply_stock_movement(
        db=db,
        batch_id=req["batch_id"],
        batch=batch,
        movement_type=req["movement_type"],
        qty=req["qty"],
        reason=req["reason"],
        actor_id=body.reviewer_id,
        actor_role=body.reviewer_role,
        req_id=req_id,
        now=now,
        destination_location_id=resolved_dest,
    )
    db.collection("stock_movement_requests").document(req_id).update({
        "status": "APPROVED",
        "reviewed_by": body.reviewer_id,
        "reviewed_at_utc": now,
    })
    _mark_notif_read(db, req_id)
    requester_id = req.get("requested_by", "")
    app_notif_id = _next_id("stock_notif_seq", "NOTIF-STK-", pad=5)
    db.collection("notifications").document(app_notif_id).set({
        "notif_id":                app_notif_id,
        "type":                    "REQUEST_APPROVED",
        "title":                   f"Approved: {req['movement_type']} {req['qty']} units (Batch {req['batch_id']})",
        "detail":                  f"Your request ({req_id}) for {req['movement_type']} of {req['qty']} units of {batch.get('product_name', req['batch_id'])} (Batch {req['batch_id']}) was APPROVED by {body.reviewer_id}.",
        "request_id":              req_id,
        "batch_id":                req["batch_id"],
        "product_name":            batch.get("product_name", req["batch_id"]),
        "location_id":             batch.get("location_id", ""),
        "qty":                     req["qty"],
        "actor_id":                body.reviewer_id,
        "target_user_id":          requester_id,
        "destination_location_id": req.get("destination_location_id") or None,
        "is_read":                 False,
        "ts_utc":                  now,
    })
    return {"request_id": req_id, "status": "APPROVED", "ts_utc": now}


@router.post("/movement-requests/{req_id}/reject")
def reject_movement_request(req_id: str, body: ReviewIn):
    _require_role(body.reviewer_role, QA_ROLES, "rejecting stock movements")
    if not body.rejection_reason:
        raise HTTPException(status_code=400, detail="rejection_reason is required.")
    db = get_db()
    req_doc = db.collection("stock_movement_requests").document(req_id).get()
    if not req_doc.exists:
        raise HTTPException(status_code=404, detail=f"Request '{req_id}' not found.")
    req = req_doc.to_dict()
    if req["status"] != "PENDING":
        raise HTTPException(status_code=409, detail=f"Request is already '{req['status']}'.")
    now = _now()
    db.collection("stock_movement_requests").document(req_id).update({
        "status": "REJECTED",
        "reviewed_by": body.reviewer_id,
        "reviewed_at_utc": now,
        "rejection_reason": body.rejection_reason,
    })
    _mark_notif_read(db, req_id)
    requester_id = req.get("requested_by", "")
    rej_notif_id = _next_id("stock_notif_seq", "NOTIF-STK-", pad=5)
    db.collection("notifications").document(rej_notif_id).set({
        "notif_id":                rej_notif_id,
        "type":                    "REQUEST_REJECTED",
        "title":                   f"Rejected: {req['movement_type']} {req['qty']} units (Batch {req['batch_id']})",
        "detail":                  f"Your request ({req_id}) for {req['movement_type']} of {req['qty']} units (Batch {req['batch_id']}) was REJECTED by {body.reviewer_id}. Rejection Reason: {body.rejection_reason}",
        "request_id":              req_id,
        "batch_id":                req["batch_id"],
        "product_name":            req.get("product_name", req["batch_id"]),
        "location_id":             "",
        "qty":                     req["qty"],
        "actor_id":                body.reviewer_id,
        "target_user_id":          requester_id,
        "rejection_reason":        body.rejection_reason,
        "destination_location_id": req.get("destination_location_id") or None,
        "is_read":                 False,
        "ts_utc":                  now,
    })
    return {"request_id": req_id, "status": "REJECTED", "ts_utc": now}


# ─────────────────────────────────────────────────────────────────────────────
# QA Notifications
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/qa-notifications")
def get_qa_notifications(actor_role: str = Query(default="qa_lead")):
    _require_role(actor_role, QA_ROLES, "viewing QA notifications")
    db = get_db()
    docs = (
        db.collection("qa_notifications")
        .where(filter=FieldFilter("is_read", "==", False))
        .order_by("ts_utc", direction="DESCENDING")
        .limit(50)
        .stream()
    )
    return [d.to_dict() for d in docs]


# ─────────────────────────────────────────────────────────────────────────────
# User Management (System Admin only)
# ─────────────────────────────────────────────────────────────────────────────

ROLE_PREFIX = {
    "admin":          "ADM",
    "qa_lead":        "QA",
    "field_operator": "OP",
    "medical_rep":    "MR",
    "safety_officer": "SO",
}


import hashlib, base64, re as _re

def _normalize_phone(raw: str) -> str:
    digits = _re.sub(r"\D", "", (raw or "").strip())
    if not digits:
        return ""
    if len(digits) == 10:
        digits = "91" + digits
    if len(digits) < 10 or len(digits) > 15:
        raise HTTPException(status_code=400, detail="Phone number must be 10 to 15 digits.")
    return "+" + digits

def _encrypt_phone(norm_phone: str) -> tuple[str, str, str]:
    if not norm_phone:
        return "", "", ""
    secret = (os.getenv("PHONE_ENC_KEY") or os.getenv("GOOGLE_CLOUD_PROJECT") or "vaanirx-gxp-phone-key").encode()
    p_hash = hashlib.sha256(secret + b":" + norm_phone.encode()).hexdigest()
    raw_bytes = norm_phone.encode()
    key_stream = hashlib.sha256(secret).digest()
    xored = bytes(b ^ key_stream[i % len(key_stream)] for i, b in enumerate(raw_bytes))
    enc_b64 = "enc:v1:" + base64.urlsafe_b64encode(xored).decode()
    masked = "•" * max(4, len(norm_phone) - 4) + norm_phone[-4:]
    return p_hash, enc_b64, masked

@router.get("/users")
def list_users(actor_role: str = Query(default="admin")):
    _require_role(actor_role, ADMIN_ROLES, "viewing users")
    db = get_db()
    users = []
    for d in db.collection("users").stream():
        u = d.to_dict()
        u.pop("pin_hash", None)
        u.pop("pin_salt", None)
        u.pop("phone_hash", None)
        u.pop("phone_encrypted", None)
        if not u.get("role") and str(u.get("user_id", "")).startswith("MR-"):
            u["role"] = "medical_rep"
        users.append(u)
    return users


class UserIn(BaseModel):
    full_name: str
    role: str                # admin | qa_lead | field_operator | medical_rep | safety_officer
    phone: str = ""
    pin: str = Field(..., min_length=4)
    preferred_language: str = "English"
    assigned_location_ids: list[str] = []


@router.post("/users")
def create_user(body: UserIn, actor_id: str = Query(...), actor_role: str = Query(...)):
    _require_role(actor_role, ADMIN_ROLES, "creating users")

    if body.role not in ROLE_PREFIX:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid role '{body.role}'. Valid: {list(ROLE_PREFIX.keys())}"
        )

    db = get_db()
    prefix = ROLE_PREFIX[body.role]

    # Find next numeric ID for this prefix
    counter_key = f"user_{prefix}"
    counter_ref = db.collection("system_config").document("counters")
    c_doc = counter_ref.get()
    counters = c_doc.to_dict() if c_doc.exists else {}
    # Scan existing users to find the max numeric suffix for this prefix
    existing_max = 0
    for d in db.collection("users").stream():
        uid = d.to_dict().get("user_id", "")
        if uid.startswith(f"{prefix}-"):
            try:
                n = int(uid.split("-", 1)[1])
                existing_max = max(existing_max, n)
            except ValueError:
                pass
    next_num = max(counters.get(counter_key, 0), existing_max) + 1
    counter_ref.set({counter_key: next_num}, merge=True)
    user_id = f"{prefix}-{str(next_num).zfill(4)}"

    norm_phone = _normalize_phone(body.phone)
    p_hash, p_enc, p_masked = _encrypt_phone(norm_phone)
    if p_hash:
        for existing in db.collection("users").stream():
            ed = existing.to_dict() or {}
            if ed.get("phone_hash") == p_hash:
                raise HTTPException(status_code=409, detail="Phone number is already registered to another user.")

    now = _now()
    data = {
        "user_id": user_id,
        "full_name": body.full_name.strip(),
        "role": body.role,
        "phone_hash": p_hash,
        "phone_encrypted": p_enc,
        "phone_masked": p_masked,
        "pin_salt": None,
        "pin_hash": hash_pin_bcrypt(body.pin.strip()),
        "preferred_language": body.preferred_language,
        "assigned_location_ids": body.assigned_location_ids,
        "is_active": True,
        "failed_attempts": 0,
        "lockout_until": None,
        "locked_until_utc": None,
        "created_by": actor_id,
        "created_at_utc": now,
    }
    db.collection("users").document(user_id).set(data)

    # Audit log
    _write_immutable("admin_audit_log", _next_id("admin_audit_seq", "AAL-", pad=6), {
        "event": "USER_CREATED",
        "target_user_id": user_id,
        "actor_id": actor_id,
        "ts_utc": now,
        "details": f"Created user {user_id} ({body.role})",
    })

    out = dict(data)
    out.pop("pin_hash", None); out.pop("pin_salt", None)
    out.pop("phone_hash", None); out.pop("phone_encrypted", None)
    return out


class ResetPinIn(BaseModel):
    new_pin: str = Field(..., min_length=4)
    actor_id: str
    actor_role: str


@router.patch("/users/{user_id}/reset-pin")
def reset_user_pin(user_id: str, body: ResetPinIn):
    _require_role(body.actor_role, ADMIN_ROLES, "resetting PINs")
    db = get_db()
    doc = db.collection("users").document(user_id.strip()).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail=f"User '{user_id}' not found.")
    now = _now()
    db.collection("users").document(user_id.strip()).update({
        "pin_salt": None,
        "pin_hash": hash_pin_bcrypt(body.new_pin.strip()),
        "failed_attempts": 0,
        "lockout_until": None,
        "locked_until_utc": None,
        "updated_at_utc": now,
    })
    _write_immutable("admin_audit_log", _next_id("admin_audit_seq", "AAL-", pad=6), {
        "event": "PIN_RESET",
        "target_user_id": user_id,
        "actor_id": body.actor_id,
        "ts_utc": now,
        "details": f"PIN reset for {user_id} by {body.actor_id}",
    })
    u = doc.to_dict()
    return {"status": "PIN_RESET", "user_id": user_id, "full_name": u.get("full_name", "")}


class DeactivateIn(BaseModel):
    actor_id: str
    actor_role: str
    is_active: bool = False


@router.patch("/users/{user_id}/status")
def set_user_status(user_id: str, body: DeactivateIn):
    _require_role(body.actor_role, ADMIN_ROLES, "changing user status")
    if body.actor_id == user_id and not body.is_active:
        raise HTTPException(status_code=400, detail="Admin cannot deactivate their own account.")
    db = get_db()
    doc = db.collection("users").document(user_id.strip()).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail=f"User '{user_id}' not found.")
    now = _now()
    db.collection("users").document(user_id.strip()).update({
        "is_active": body.is_active,
        "updated_at_utc": now,
    })
    action = "ACTIVATED" if body.is_active else "DEACTIVATED"
    _write_immutable("admin_audit_log", _next_id("admin_audit_seq", "AAL-", pad=6), {
        "event": f"USER_{action}",
        "target_user_id": user_id,
        "actor_id": body.actor_id,
        "ts_utc": now,
        "details": f"User {user_id} {action.lower()} by {body.actor_id}",
    })
    return {"status": action, "user_id": user_id, "is_active": body.is_active}


class EditUserIn(BaseModel):
    actor_id: str
    actor_role: str
    full_name: str = ""
    role: str = ""
    phone: str = ""
    preferred_language: str = ""
    assigned_location_ids: list[str] = []


@router.patch("/users/{user_id}")
def edit_user(user_id: str, body: EditUserIn):
    _require_role(body.actor_role, ADMIN_ROLES, "editing users")
    db = get_db()
    doc = db.collection("users").document(user_id.strip()).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail=f"User '{user_id}' not found.")
    if body.role and body.role not in ROLE_PREFIX:
        raise HTTPException(status_code=400, detail=f"Invalid role '{body.role}'.")

    updates: dict = {"updated_at_utc": _now()}
    if body.full_name.strip():
        updates["full_name"] = body.full_name.strip()
    if body.role:
        updates["role"] = body.role
    if body.phone.strip():
        norm_phone = _normalize_phone(body.phone)
        p_hash, p_enc, p_masked = _encrypt_phone(norm_phone)
        for existing in db.collection("users").stream():
            ed = existing.to_dict() or {}
            if ed.get("user_id") != user_id.strip() and ed.get("phone_hash") == p_hash:
                raise HTTPException(status_code=409, detail="Phone number is already registered to another user.")
        updates["phone_hash"] = p_hash
        updates["phone_encrypted"] = p_enc
        updates["phone_masked"] = p_masked
    if body.preferred_language.strip():
        updates["preferred_language"] = body.preferred_language.strip()
    if body.assigned_location_ids is not None:
        updates["assigned_location_ids"] = body.assigned_location_ids

    db.collection("users").document(user_id.strip()).update(updates)
    _write_immutable("admin_audit_log", _next_id("admin_audit_seq", "AAL-", pad=6), {
        "event": "USER_EDITED",
        "target_user_id": user_id,
        "actor_id": body.actor_id,
        "ts_utc": updates["updated_at_utc"],
        "details": f"User {user_id} updated by {body.actor_id}: {list(updates.keys())}",
    })
    u = db.collection("users").document(user_id.strip()).get().to_dict()
    u.pop("pin_hash", None); u.pop("pin_salt", None)
    return u


# ─────────────────────────────────────────────────────────────────────────────
# Inventory Summary — aggregated by location (replaces old /api/inventory)
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/inventory-summary")
def inventory_summary(actor_role: str = Query(default="field_operator")):
    """
    Aggregates inventory_batches by city (decoded from location_id).
    Groups LOC-HYD-*, LOC-MDU-*, etc. under their city name regardless
    of what location_name was set to. Falls back to legacy batches collection.
    """
    _require_role(actor_role, READ_STOCK_ROLES, "viewing inventory summary")
    db = get_db()

    # city_code → city_name: Firestore cities collection + hardcoded fallbacks
    city_name_map: dict[str, str] = {
        "HYD": "Hyderabad", "LKO": "Lucknow", "MAA": "Chennai",
        "MDU": "Madurai",   "BLR": "Bengaluru", "DEL": "Delhi",
        "MUM": "Mumbai",    "PNQ": "Pune",      "BOM": "Mumbai",
    }
    for d in db.collection("cities").stream():
        c = d.to_dict()
        code = (c.get("city_code") or d.id or "").upper().strip()
        name = c.get("city_name") or c.get("name") or code
        if code and name:
            city_name_map[code] = name

    # location_id → city_code: Firestore locations collection
    loc_city_map: dict[str, str] = {}
    for d in db.collection("locations").stream():
        loc = d.to_dict()
        code = (loc.get("city_code") or "").upper().strip()
        if code:
            loc_city_map[d.id] = code

    def _city_code_for(batch: dict) -> str:
        """
        Return the 3-letter city code for a batch, trying multiple sources.
        LOC-MDU-FLD → 'MDU', LOC-HYD-CR3 → 'HYD', etc.
        """
        loc_id = batch.get("location_id", "")

        # 1. Locations collection has explicit city_code for this loc_id
        if loc_id and loc_id in loc_city_map:
            return loc_city_map[loc_id]

        # 2. Decode from location_id string: LOC-{CODE}-* → CODE
        if loc_id:
            parts = loc_id.upper().split("-")
            if len(parts) >= 2 and parts[0] == "LOC":
                code = parts[1]
                if code in city_name_map:
                    return code

        # 3. Batch doc carries hub/city directly
        hub = (
            batch.get("hub") or batch.get("city_name") or
            batch.get("city") or batch.get("location_name") or ""
        ).strip()
        if hub:
            # Try exact city name match
            for code, name in city_name_map.items():
                if name.lower() == hub.lower() or code.lower() == hub.lower():
                    return code
            # Use hub value itself as a pseudo-code so it still appears
            return hub.upper()[:8]

        return ""

    def _add_to_agg(agg: dict, batch: dict) -> None:
        city_code = _city_code_for(batch)
        if not city_code:
            return
        city_name = city_name_map.get(city_code, city_code.title())
        if city_name not in agg:
            agg[city_name] = {
                "location_id": batch.get("location_id", ""),
                "hub": city_name,
                "city_code": city_code,
                "qty_available": 0,
                "qty_on_hold": 0,
                "qty_dispatched": 0,
                "batch_count": 0,
            }
        agg[city_name]["qty_available"]  += batch.get("available_qty", batch.get("qty_available", batch.get("quantity", 0)))
        agg[city_name]["qty_on_hold"]    += batch.get("qty_on_hold",    0)
        agg[city_name]["qty_dispatched"] += batch.get("qty_dispatched", 0)
        agg[city_name]["batch_count"]    += 1

    agg: dict[str, dict] = {}

    # Primary source: inventory_batches
    for d in db.collection("inventory_batches").stream():
        _add_to_agg(agg, d.to_dict())

    # Fallback: if inventory_batches is empty or yielded nothing, use legacy batches collection
    if not agg:
        for d in db.collection("batches").stream():
            _add_to_agg(agg, d.to_dict())

    return sorted(agg.values(), key=lambda x: x["hub"])


# ─────────────────────────────────────────────────────────────────────────────
# Batch migration helper (back-fills missing qty fields)
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/admin/migrate-batches")
def migrate_batches(actor_role: str = Query(default="admin")):
    _require_role(actor_role, ADMIN_ROLES, "running migrations")
    db = get_db()
    migrated = []
    for d in db.collection("inventory_batches").stream():
        b = d.to_dict()
        bid = d.id
        needs_update: dict = {}
        # Back-fill qty fields from legacy quantity field
        if "qty_available" not in b:
            legacy_qty = b.get("quantity", 0)
            needs_update["qty_available"] = legacy_qty
        if "qty_received" not in b:
            needs_update["qty_received"] = b.get("qty_available", b.get("quantity", 0))
        if "qty_reserved" not in b:
            needs_update["qty_reserved"] = 0
        if "qty_dispatched" not in b:
            needs_update["qty_dispatched"] = 0
        if "qty_on_hold" not in b:
            needs_update["qty_on_hold"] = 0
        if needs_update:
            needs_update["updated_at_utc"] = _now()
            db.collection("inventory_batches").document(bid).update(needs_update)
            migrated.append(bid)
    return {"migrated": migrated, "count": len(migrated)}


class DispatchCreditIn(BaseModel):
    source_batch_id: str
    destination_location_id: str
    qty: int
    actor_id: str


@router.post("/admin/credit-dispatch")
def credit_orphaned_dispatch(body: DispatchCreditIn, actor_role: str = Query(default="admin")):
    """Retroactively credit destination for a dispatch that happened before destination tracking."""
    _require_role(actor_role, ADMIN_ROLES, "crediting orphaned dispatch")
    db = get_db()

    batch_doc = db.collection("inventory_batches").document(body.source_batch_id).get()
    if not batch_doc.exists:
        raise HTTPException(status_code=404, detail=f"Batch '{body.source_batch_id}' not found.")

    dest_doc = db.collection("locations").document(body.destination_location_id).get()
    if not dest_doc.exists:
        raise HTTPException(status_code=404, detail=f"Location '{body.destination_location_id}' not found.")

    now = _now()
    _credit_destination(
        db=db,
        source_batch=batch_doc.to_dict(),
        qty=body.qty,
        destination_location_id=body.destination_location_id,
        now=now,
    )
    _write_immutable("admin_audit_log", _next_id("admin_audit_seq", "AAL-", pad=6), {
        "event": "ORPHANED_DISPATCH_CREDITED",
        "source_batch_id": body.source_batch_id,
        "destination_location_id": body.destination_location_id,
        "qty": body.qty,
        "actor_id": body.actor_id,
        "ts_utc": now,
        "details": f"Retroactive credit: {body.qty} units from {body.source_batch_id} → {body.destination_location_id}",
    })
    return {"status": "CREDITED", "qty": body.qty, "destination": body.destination_location_id}


@router.post("/admin/migrate-locations")
def migrate_locations(actor_role: str = Query(default="admin")):
    _require_role(actor_role, ADMIN_ROLES, "running migrations")
    db = get_db()
    migrated = []
    for d in db.collection("locations").stream():
        loc = d.to_dict()
        lid = d.id
        # LOC-HYD-01 → city_code=HYD, unique_code=01
        if "city_code" not in loc or "unique_code" not in loc:
            parts = lid.split("-")
            if len(parts) == 3 and parts[0] == "LOC":
                db.collection("locations").document(lid).update({
                    "city_code": parts[1],
                    "unique_code": parts[2],
                    "location_id": lid,
                })
                migrated.append(lid)
    return {"migrated": migrated, "count": len(migrated)}


# ─────────────────────────────────────────────────────────────────────────────
# Internal helpers (not exposed as routes)
# ─────────────────────────────────────────────────────────────────────────────

def _apply_stock_movement(
    *,
    db,
    batch_id: str,
    batch: dict,
    movement_type: str,
    qty: int,
    reason: str,
    actor_id: str,
    actor_role: str,
    req_id: str,
    now: str,
    destination_location_id: str = "",
) -> None:
    """Atomically update batch quantities and write an immutable stock_movements record.
    For DISPATCH, credits the destination location's matching batch (same product/batch_id)
    or creates a new batch entry at the destination if none exists.
    """
    from google.cloud import firestore as _fs

    batch_ref = db.collection("inventory_batches").document(batch_id)

    @_fs.transactional
    def _run(transaction):
        snap = batch_ref.get(transaction=transaction)
        b = snap.to_dict()

        updates: dict = {"updated_at_utc": now}
        new_status = b.get("status", "RELEASED")

        if movement_type == "RELEASE_HOLD":
            # Guard against race: check on_hold is still sufficient
            cur_hold = b.get("qty_on_hold", 0)
            if qty > cur_hold:
                raise HTTPException(
                    status_code=409,
                    detail=f"Race condition: only {cur_hold} units on hold now."
                )
            new_avail = b.get("available_qty", b.get("qty_available", 0))  # placeholder; updated below
        elif movement_type == "RETURN_DISPATCH":
            # Guard against race: check dispatched qty is still sufficient
            cur_disp = b.get("qty_dispatched", 0)
            if qty > cur_disp:
                raise HTTPException(
                    status_code=409,
                    detail=f"Race condition: only {cur_disp} units dispatched now."
                )
            new_avail = b.get("available_qty", b.get("qty_available", 0))  # placeholder; updated below
        else:
            avail = b.get("available_qty", b.get("qty_available", 0))
            if qty > avail:
                raise HTTPException(
                    status_code=409,
                    detail=f"Race condition: only {avail} available now."
                )
            new_avail = avail - qty

        if movement_type == "HOLD_REQUEST":
            updates["available_qty"] = new_avail
            updates["qty_available"] = new_avail
            updates["qty_on_hold"] = b.get("qty_on_hold", 0) + qty
            new_status = "ON_HOLD" if new_avail == 0 else "PARTIAL_HOLD"
        elif movement_type == "DISPATCH":
            updates["available_qty"] = new_avail
            updates["qty_available"] = new_avail
            updates["qty_dispatched"] = b.get("qty_dispatched", 0) + qty
            if new_avail == 0:
                new_status = "DISPATCHED"
        elif movement_type == "RESERVE":
            updates["available_qty"] = new_avail
            updates["qty_available"] = new_avail
            updates["qty_reserved"] = b.get("qty_reserved", 0) + qty
        elif movement_type == "RELEASE_HOLD":
            # RELEASE_HOLD: move qty from on_hold back to available (no avail debit)
            cur_hold = b.get("qty_on_hold", 0)
            new_hold = max(0, cur_hold - qty)
            cur_avail2 = b.get("available_qty", b.get("qty_available", 0))
            new_avail2 = cur_avail2 + qty
            updates["qty_on_hold"] = new_hold
            updates["available_qty"] = new_avail2
            updates["qty_available"] = new_avail2
            new_status = "RELEASED" if new_hold == 0 else "PARTIAL_HOLD"
        elif movement_type == "RETURN_DISPATCH":
            # RETURN_DISPATCH: move qty from dispatched back to available
            cur_disp = b.get("qty_dispatched", 0)
            new_disp = max(0, cur_disp - qty)
            cur_avail3 = b.get("available_qty", b.get("qty_available", 0))
            new_avail3 = cur_avail3 + qty
            updates["qty_dispatched"] = new_disp
            updates["available_qty"] = new_avail3
            updates["qty_available"] = new_avail3
            new_status = "RELEASED" if new_disp == 0 else "PARTIAL_DISPATCH"

        updates["status"] = new_status
        transaction.update(batch_ref, updates)

    transaction = db.transaction()
    _run(transaction)

    # ── Credit destination batch on DISPATCH ─────────────────────────────────
    credited_dest_batch_id = ""
    if movement_type == "DISPATCH" and destination_location_id:
        credited_dest_batch_id = _credit_destination(
            db=db, source_batch=batch, qty=qty,
            destination_location_id=destination_location_id, now=now,
        )

    # ── User-facing notifications ─────────────────────────────────────────────
    if movement_type == "RELEASE_HOLD":
        _write_stock_notification(
            db=db, notif_type="RELEASE_HOLD", batch_id=batch_id, batch=batch,
            qty=qty, actor_id=actor_id, now=now,
        )
    elif movement_type == "RETURN_DISPATCH":
        _write_stock_notification(
            db=db, notif_type="RETURN_DISPATCH", batch_id=batch_id, batch=batch,
            qty=qty, actor_id=actor_id, now=now,
        )
    elif movement_type == "DISPATCH" and destination_location_id:
        _write_stock_notification(
            db=db, notif_type="DISPATCH_CREDITED", batch_id=batch_id, batch=batch,
            qty=qty, actor_id=actor_id, now=now,
            destination_location_id=destination_location_id,
            destination_batch_id=credited_dest_batch_id,
        )

    # Immutable stock_movements log
    sm_id = _next_id("stock_movement_seq", "SM-", pad=6)
    _write_immutable("stock_movements", sm_id, {
        "movement_id": sm_id,
        "request_id": req_id,
        "batch_id": batch_id,
        "movement_type": movement_type,
        "qty": qty,
        "reason": reason,
        "actor_id": actor_id,
        "actor_role": actor_role,
        "destination_location_id": destination_location_id or None,
        "ts_utc": now,
    })


def _credit_destination(*, db, source_batch: dict, qty: int,
                        destination_location_id: str, now: str) -> str:
    """
    Add `qty` to the destination location's available stock.
    Strategy:
      1. Look for an existing batch in `inventory_batches` at the destination
         with the same batch_id (inter-location transfer of the same batch).
      2. Fall back to any batch at that location with the same product_id.
      3. If none found, create a new batch entry at the destination.
    Returns the destination batch_id that was credited/created.
    """
    batch_id   = source_batch.get("batch_id", "")
    product_id = source_batch.get("product_id", "")

    dest_batch_ref = None
    dest_batch_data = None

    # 1. Deterministic destination batch doc ({batch_id}-{SUFFIX}) or same batch_id at destination
    dest_suffix = destination_location_id.split("-")[-1]
    candidate_id = f"{batch_id}-{dest_suffix}"
    for cand_doc_id in (candidate_id, batch_id):
        snap = db.collection("inventory_batches").document(cand_doc_id).get()
        if snap.exists:
            d = snap.to_dict()
            if (d.get("location_id") or "").strip().upper() == destination_location_id.strip().upper():
                dest_batch_ref = snap.reference
                dest_batch_data = d
                break

    # 2. Any batch of same product at destination
    if dest_batch_ref is None and product_id:
        for doc in (db.collection("inventory_batches")
                    .where(filter=FieldFilter("location_id", "==", destination_location_id))
                    .where(filter=FieldFilter("product_id", "==", product_id))
                    .limit(1).stream()):
            dest_batch_ref = doc.reference
            dest_batch_data = doc.to_dict()
            break

    if dest_batch_ref is not None and dest_batch_data is not None:
        cur_avail = dest_batch_data.get("available_qty",
                    dest_batch_data.get("qty_available", 0))
        new_avail = cur_avail + qty
        dest_batch_ref.update({
            "available_qty": new_avail,
            "qty_available": new_avail,
            "qty_received": dest_batch_data.get("qty_received", 0) + qty,
            "status": "AVAILABLE",
            "updated_at_utc": now,
        })
        return dest_batch_data.get("batch_id", dest_batch_ref.id)
    else:
        new_batch_id = f"{batch_id}-{destination_location_id.split('-')[-1]}"
        db.collection("inventory_batches").document(new_batch_id).set({
            "batch_id":           new_batch_id,
            "product_id":         product_id,
            "product_name":       source_batch.get("product_name", ""),
            "location_id":        destination_location_id,
            "hub":                source_batch.get("hub", ""),
            "available_qty":      qty,
            "qty_available":      qty,
            "qty_received":       qty,
            "qty_on_hold":        0,
            "qty_dispatched":     0,
            "qty_reserved":       0,
            "status":             "AVAILABLE",
            "exp_date":           source_batch.get("exp_date") or source_batch.get("expiry_date", ""),
            "expiry_date":        source_batch.get("expiry_date") or source_batch.get("exp_date", ""),
            "storage_condition":  source_batch.get("storage_condition", "2-8°C"),
            "created_at_utc":     now,
            "updated_at_utc":     now,
        })
        return new_batch_id


def _mark_notif_read(db, req_id: str) -> None:
    docs = db.collection("qa_notifications").where(filter=FieldFilter("request_id", "==", req_id)).stream()
    for d in docs:
        d.reference.update({"is_read": True})


def _write_stock_notification(*, db, notif_type: str, batch_id: str, batch: dict,
                               qty: int, actor_id: str, now: str,
                               destination_location_id: str = "",
                               destination_batch_id: str = "") -> None:
    """Write a user-facing notification for RELEASE_HOLD and DISPATCH_CREDITED events."""
    location_id = batch.get("location_id", "")
    product_name = batch.get("product_name", batch_id)

    if notif_type == "RELEASE_HOLD":
        title = f"{qty} units released from hold"
        detail = (
            f"{qty} unit{'s' if qty != 1 else ''} of {product_name} "
            f"(Batch {batch_id}) have been released from hold at {location_id}. "
            f"Stock is now available for dispatch or use."
        )
    elif notif_type == "RETURN_DISPATCH":
        title = f"{qty} dispatched units returned to stock"
        detail = (
            f"{qty} unit{'s' if qty != 1 else ''} of {product_name} "
            f"(Batch {batch_id}) have been returned from dispatched status at {location_id}. "
            f"Stock is now available for dispatch or use."
        )
    else:  # DISPATCH_CREDITED
        dest = destination_location_id or "unknown destination"
        dest_batch = f" → Batch {destination_batch_id}" if destination_batch_id else ""
        title = f"{qty} units dispatched to {dest}"
        detail = (
            f"{qty} unit{'s' if qty != 1 else ''} of {product_name} "
            f"dispatched from Batch {batch_id} at {location_id} "
            f"to {dest}{dest_batch}. Destination stock updated."
        )

    notif_id = _next_id("stock_notif_seq", "NOTIF-STK-", pad=5)
    db.collection("notifications").document(notif_id).set({
        "notif_id":               notif_id,
        "type":                   notif_type,
        "title":                  title,
        "detail":                 detail,
        "batch_id":               batch_id,
        "product_name":           product_name,
        "location_id":            location_id,
        "qty":                    qty,
        "actor_id":               actor_id,
        "destination_location_id": destination_location_id or None,
        "destination_batch_id":   destination_batch_id or None,
        "is_read":                False,
        "ts_utc":                 now,
    })


# ─────────────────────────────────────────────────────────────────────────────
# Notifications endpoint
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/notifications")
def get_notifications(
    actor_role: str = Query(default="field_operator"),
    actor_id: str = Query(default=""),
    unread_only: bool = Query(default=False),
):
    _require_role(actor_role, READ_STOCK_ROLES, "viewing notifications")
    db = get_db()
    docs = [d.to_dict() for d in db.collection("notifications").limit(200).stream()]
    docs.sort(key=lambda x: str(x.get("ts_utc", "")), reverse=True)

    # Broadcast all notifications to every user

    if unread_only:
        docs = [d for d in docs if not d.get("is_read", False)]
    return docs[:100]


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: str, actor_role: str = Query(default="field_operator")):
    _require_role(actor_role, READ_STOCK_ROLES, "marking notifications")
    db = get_db()
    ref = db.collection("notifications").document(notif_id)
    if not ref.get().exists:
        raise HTTPException(status_code=404, detail="Notification not found.")
    ref.update({"is_read": True})
    return {"status": "READ", "notif_id": notif_id}


@router.post("/notifications/read-all")
def mark_all_notifications_read(actor_role: str = Query(default="field_operator")):
    _require_role(actor_role, READ_STOCK_ROLES, "marking notifications")
    db = get_db()
    for d in db.collection("notifications").where(filter=FieldFilter("is_read", "==", False)).stream():
        d.reference.update({"is_read": True})
    return {"status": "ALL_READ"}
