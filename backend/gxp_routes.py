"""
VaaniRx GxP API Routes — FastAPI
Mounted at /api/gxp on the main app.

Security tiers:
  - Tier-1 endpoints: require role-based authorization
  - Tier-2 endpoints: READ-ONLY (no PUT/PATCH/DELETE exposed at API layer)
  - GxP-critical writes: require step-up PIN in request body
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .gxp_auth import (
    AuthError,
    admin_reset_pin,
    authenticate_user,
    create_pin_credentials,
)
from .gxp_database import get_db_session
from .gxp_inventory import (
    InventoryError,
    apply_movement,
    create_deviation,
    create_pv_case,
    get_batch,
    get_expiring_soon,
    get_movement_history,
)
from .gxp_models import (
    AdminAuditLog,
    AuditLog,
    City,
    DeviationQMS,
    InventoryBatch,
    Location,
    Product,
    PVCase,
    StockMovement,
    User,
)

router = APIRouter(prefix="/api/gxp", tags=["GxP"])

DB = Annotated[AsyncSession, Depends(get_db_session)]


# ---------------------------------------------------------------------------
# Shared guards
# ---------------------------------------------------------------------------

def _require_roles(*roles: str):
    """Returns a dependency that checks user role against allowed roles."""
    async def _guard(user_id: str, db: DB) -> User:
        result = await db.execute(select(User).where(User.user_id == user_id))
        user = result.scalar_one_or_none()
        if not user or not user.is_active:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found or inactive.")
        if user.role not in roles:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                f"Role '{user.role}' is not permitted. Required: {list(roles)}"
            )
        return user
    return _guard


def _http(err: Exception) -> HTTPException:
    if isinstance(err, AuthError):
        return HTTPException(status.HTTP_401_UNAUTHORIZED, str(err))
    if isinstance(err, InventoryError):
        return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(err))
    if isinstance(err, PermissionError):
        return HTTPException(status.HTTP_403_FORBIDDEN, str(err))
    return HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, str(err))


# ════════════════════════════════════════════════════════════════════════════════
# AUTH
# ════════════════════════════════════════════════════════════════════════════════

class LoginRequest(BaseModel):
    user_id: str
    pin: str = Field(..., min_length=4, max_length=10)


class LoginResponse(BaseModel):
    user_id: str
    role: str
    full_name: str
    preferred_language: str
    assigned_location_ids: list[str]


@router.post("/auth/login", response_model=LoginResponse)
async def login(body: LoginRequest, db: DB):
    try:
        user = await authenticate_user(db, body.user_id, body.pin)
    except AuthError as e:
        raise _http(e)
    return LoginResponse(
        user_id               = user.user_id,
        role                  = user.role,
        full_name             = user.full_name,
        preferred_language    = user.preferred_language,
        assigned_location_ids = user.assigned_location_ids or [],
    )


# ════════════════════════════════════════════════════════════════════════════════
# USERS (admin only)
# ════════════════════════════════════════════════════════════════════════════════

class CreateUserRequest(BaseModel):
    user_id: str = Field(..., pattern=r"^[A-Z]+-\d+$")  # OP-101, QA-202
    full_name: str
    role: Literal["field_operator", "medical_rep", "qa_lead", "safety_officer", "admin"]
    pin: str = Field(..., min_length=4, max_length=10)
    preferred_language: str = "English"
    assigned_location_ids: list[str] = []


@router.post("/users", status_code=status.HTTP_201_CREATED)
async def create_user(
    body: CreateUserRequest,
    db: DB,
    admin_id: str,          # passed as query param — admin's user_id
):
    # Admin role guard
    result = await db.execute(select(User).where(User.user_id == admin_id))
    admin = result.scalar_one_or_none()
    if not admin or admin.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only admins can create users.")

    salt, pin_hash = create_pin_credentials(body.pin)
    user = User(
        user_id               = body.user_id,
        full_name             = body.full_name,
        role                  = body.role,
        pin_salt              = salt,
        pin_hash              = pin_hash,
        preferred_language    = body.preferred_language,
        assigned_location_ids = body.assigned_location_ids,
    )
    db.add(user)

    # Governance log
    from sqlalchemy import text
    seq = (await db.execute(text("SELECT nextval('seq_admin_audit_log')"))).scalar_one()
    log = AdminAuditLog(
        admin_log_id   = f"ADM-LOG-{seq}",
        admin_id       = admin_id,
        action_type    = "USER_CREATE",
        target_id      = body.user_id,
        change_summary = {"role": body.role, "created_by": admin_id},
    )
    db.add(log)
    await db.commit()
    return {"user_id": user.user_id, "role": user.role}


class PinResetRequest(BaseModel):
    admin_id: str
    target_user_id: str
    new_pin: str = Field(..., min_length=4, max_length=10)


@router.post("/users/reset-pin")
async def reset_pin(body: PinResetRequest, db: DB):
    try:
        await admin_reset_pin(db, body.admin_id, body.target_user_id, body.new_pin)
    except AuthError as e:
        raise _http(e)
    return {"status": "PIN_RESET_OK", "target": body.target_user_id}


# ════════════════════════════════════════════════════════════════════════════════
# INVENTORY BATCHES
# ════════════════════════════════════════════════════════════════════════════════

class CreateBatchRequest(BaseModel):
    batch_id: str = Field(..., pattern=r"^B-\d+$")
    product_id: str
    location_id: str
    mfg_date: date
    expiry_date: date
    req_min_temp: float
    req_max_temp: float
    total_qty: int = Field(..., gt=0)

    @field_validator("batch_id")
    @classmethod
    def _check_prefix(cls, v):
        if not v.startswith("B-"):
            raise ValueError("batch_id must start with 'B-'")
        return v


@router.post("/batches", status_code=status.HTTP_201_CREATED)
async def create_batch(body: CreateBatchRequest, creator_id: str, db: DB):
    result = await db.execute(select(User).where(User.user_id == creator_id))
    creator = result.scalar_one_or_none()
    if not creator or creator.role not in ("qa_lead", "admin"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only qa_lead or admin can create batches.")

    batch = InventoryBatch(
        batch_id      = body.batch_id,
        product_id    = body.product_id,
        location_id   = body.location_id,
        mfg_date      = body.mfg_date,
        expiry_date   = body.expiry_date,
        req_min_temp  = body.req_min_temp,
        req_max_temp  = body.req_max_temp,
        total_qty     = body.total_qty,
    )
    db.add(batch)
    try:
        await db.commit()
    except Exception as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e))
    return {"batch_id": batch.batch_id, "available_qty": batch.available_qty}


@router.get("/batches/{batch_id}")
async def read_batch(batch_id: str, db: DB):
    batch = await get_batch(db, batch_id)
    if not batch:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Batch {batch_id!r} not found.")
    return {
        "batch_id":      batch.batch_id,
        "product_id":    batch.product_id,
        "location_id":   batch.location_id,
        "total_qty":     batch.total_qty,
        "on_hold_qty":   batch.on_hold_qty,
        "reserved_qty":  batch.reserved_qty,
        "dispatched_qty": batch.dispatched_qty,
        "available_qty": batch.available_qty,
        "expiry_date":   batch.expiry_date.isoformat(),
        "has_movements": batch.has_movements,
        "excursion_exposure_minutes": batch.excursion_exposure_minutes,
    }


@router.get("/batches/expiring-soon")
async def expiring_soon(db: DB, warning_days: int = 30, location_id: Optional[str] = None):
    batches = await get_expiring_soon(db, warning_days, location_id)
    return [
        {"batch_id": b.batch_id, "product_id": b.product_id,
         "expiry_date": b.expiry_date.isoformat(), "available_qty": b.available_qty}
        for b in batches
    ]


# ════════════════════════════════════════════════════════════════════════════════
# STOCK MOVEMENTS (GxP-critical writes)
# ════════════════════════════════════════════════════════════════════════════════

class MovementRequest(BaseModel):
    batch_id:     str
    movement_type: Literal["HOLD", "QA_RELEASE", "DISPATCH", "ADJUSTMENT"]
    qty:          int = Field(..., gt=0)
    reason:       str = Field(..., min_length=11)
    performer_id: str
    pin:          Optional[str] = None   # required for HOLD / QA_RELEASE
    signature_meaning: str = ""


@router.post("/movements", status_code=status.HTTP_201_CREATED)
async def record_movement(body: MovementRequest, db: DB):
    # HOLD and QA_RELEASE require step-up PIN
    if body.movement_type in ("HOLD", "QA_RELEASE") and not body.pin:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"{body.movement_type} requires step-up PIN."
        )
    try:
        movement = await apply_movement(
            db,
            batch_id          = body.batch_id,
            movement_type     = body.movement_type,
            qty               = body.qty,
            reason            = body.reason,
            performer_id      = body.performer_id,
            pin               = body.pin,
            signature_meaning = body.signature_meaning or f"{body.movement_type} authorized by {body.performer_id}",
        )
    except (InventoryError, AuthError, PermissionError) as e:
        raise _http(e)
    return {"movement_id": movement.movement_id, "created_at": movement.created_at.isoformat()}


@router.get("/movements/{batch_id}")
async def movement_history(batch_id: str, db: DB, limit: int = 50):
    history = await get_movement_history(db, batch_id, limit)
    return [
        {
            "movement_id":   m.movement_id,
            "movement_type": m.movement_type,
            "qty_changed":   m.qty_changed,
            "mandatory_reason": m.mandatory_reason,
            "performer_id":  m.performer_id,
            "created_at":    m.created_at.isoformat(),
        }
        for m in history
    ]


# ════════════════════════════════════════════════════════════════════════════════
# DEVIATIONS QMS
# ════════════════════════════════════════════════════════════════════════════════

class DeviationRequest(BaseModel):
    batch_id:          str
    location_id:       str
    excursion_details: dict   # {temp_recorded, threshold_max, duration_minutes, sensor_id}
    performer_id:      str
    pin:               str    # mandatory — deviation creation is always GxP-critical


@router.post("/deviations", status_code=status.HTTP_201_CREATED)
async def raise_deviation(body: DeviationRequest, db: DB):
    try:
        dev = await create_deviation(
            db,
            batch_id          = body.batch_id,
            location_id       = body.location_id,
            excursion_details = body.excursion_details,
            performer_id      = body.performer_id,
            pin               = body.pin,
        )
    except (InventoryError, AuthError, PermissionError) as e:
        raise _http(e)
    return {"deviation_id": dev.deviation_id, "status": dev.status, "created_at": dev.created_at.isoformat()}


@router.get("/deviations")
async def list_deviations(
    db: DB,
    status_filter: Optional[str] = None,
    limit: int = 50,
):
    q = select(DeviationQMS).order_by(DeviationQMS.created_at.desc()).limit(limit)
    if status_filter:
        q = q.where(DeviationQMS.status == status_filter)
    result = await db.execute(q)
    rows = result.scalars().all()
    return [
        {
            "deviation_id":      r.deviation_id,
            "batch_id":          r.batch_id,
            "location_id":       r.location_id,
            "excursion_details": r.excursion_details,
            "status":            r.status,
            "created_at":        r.created_at.isoformat(),
        }
        for r in rows
    ]


# ════════════════════════════════════════════════════════════════════════════════
# PV CASES
# ════════════════════════════════════════════════════════════════════════════════

class PVCaseRequest(BaseModel):
    product_id:            str
    adverse_event_summary: str = Field(..., min_length=11)
    reporter_id:           str


@router.post("/pv-cases", status_code=status.HTTP_201_CREATED)
async def report_pv_case(body: PVCaseRequest, db: DB):
    try:
        case = await create_pv_case(
            db,
            product_id            = body.product_id,
            adverse_event_summary = body.adverse_event_summary,
            reporter_id           = body.reporter_id,
        )
    except (InventoryError, PermissionError) as e:
        raise _http(e)
    return {"pv_id": case.pv_id, "status": case.status, "created_at": case.created_at.isoformat()}


@router.get("/pv-cases")
async def list_pv_cases(db: DB, status_filter: Optional[str] = None, limit: int = 50):
    q = select(PVCase).order_by(PVCase.created_at.desc()).limit(limit)
    if status_filter:
        q = q.where(PVCase.status == status_filter)
    result = await db.execute(q)
    rows = result.scalars().all()
    return [
        {"pv_id": r.pv_id, "product_id": r.product_id,
         "adverse_event_summary": r.adverse_event_summary,
         "status": r.status, "created_at": r.created_at.isoformat()}
        for r in rows
    ]


# ════════════════════════════════════════════════════════════════════════════════
# AUDIT LOG (READ-ONLY — no create/update/delete endpoints)
# ════════════════════════════════════════════════════════════════════════════════

@router.get("/audit-log")
async def audit_log(
    db: DB,
    operator_id: Optional[str] = None,
    reference_id: Optional[str] = None,
    limit: int = 100,
):
    q = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
    if operator_id:
        q = q.where(AuditLog.operator_id == operator_id)
    if reference_id:
        q = q.where(AuditLog.action_reference_id == reference_id)
    result = await db.execute(q)
    rows = result.scalars().all()
    return [
        {
            "audit_id":             r.audit_id,
            "operator_id":          r.operator_id,
            "action_reference_id":  r.action_reference_id,
            "signature_meaning":    r.signature_meaning,
            "step_up_pin_verified": r.step_up_pin_verified,
            "created_at":           r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/admin-audit-log")
async def admin_audit_log(db: DB, admin_id: Optional[str] = None, limit: int = 100):
    q = select(AdminAuditLog).order_by(AdminAuditLog.created_at.desc()).limit(limit)
    if admin_id:
        q = q.where(AdminAuditLog.admin_id == admin_id)
    result = await db.execute(q)
    rows = result.scalars().all()
    return [
        {
            "admin_log_id":   r.admin_log_id,
            "admin_id":       r.admin_id,
            "action_type":    r.action_type,
            "target_id":      r.target_id,
            "change_summary": r.change_summary,
            "created_at":     r.created_at.isoformat(),
        }
        for r in rows
    ]
