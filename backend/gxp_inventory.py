"""
VaaniRx GxP Inventory Service — Atomic Operations
Every quantity change:
  1. Locks the inventory_batches row with SELECT FOR UPDATE
  2. Validates available_qty >= 0 before committing
  3. Writes an immutable StockMovement in the same transaction
  4. Sets has_movements = True to lock core batch fields
  5. Writes an AuditLog entry when step-up PIN is provided
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal, Optional

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from .gxp_models import AuditLog, DeviationQMS, InventoryBatch, PVCase, StockMovement
from .gxp_auth import verify_step_up_pin, AuthError


# ---------------------------------------------------------------------------
# Type aliases
# ---------------------------------------------------------------------------
MovementType = Literal["HOLD", "QA_RELEASE", "DISPATCH", "ADJUSTMENT"]


# ---------------------------------------------------------------------------
# Sequential ID helpers
# ---------------------------------------------------------------------------

async def _next_movement_id(session: AsyncSession) -> str:
    result = await session.execute(text("SELECT nextval('seq_stock_movement')"))
    return f"MOV-{result.scalar_one()}"


async def _next_deviation_id(session: AsyncSession) -> str:
    year = datetime.now(timezone.utc).year
    result = await session.execute(text("SELECT nextval('seq_deviation')"))
    seq = str(result.scalar_one()).zfill(4)
    return f"DEV-{year}-{seq}"


async def _next_pv_id(session: AsyncSession) -> str:
    year = datetime.now(timezone.utc).year
    result = await session.execute(text("SELECT nextval('seq_pv_case')"))
    seq = str(result.scalar_one()).zfill(4)
    return f"PV-{year}-{seq}"


# ---------------------------------------------------------------------------
# Core atomic movement
# ---------------------------------------------------------------------------

class InventoryError(Exception):
    """Raised when a quantity operation cannot be completed safely."""


async def apply_movement(
    session:          AsyncSession,
    batch_id:         str,
    movement_type:    MovementType,
    qty:              int,
    reason:           str,
    performer_id:     str,
    *,
    pin:              Optional[str] = None,
    signature_meaning: str = "",
) -> StockMovement:
    """
    Atomically apply a stock movement to inventory_batches and record it
    in stock_movements.  If `pin` is supplied the operation is treated as
    GxP-critical: step-up PIN verification is enforced and an AuditLog
    entry is written inside the same transaction.

    Raises:
        InventoryError  — insufficient stock, invalid batch state.
        AuthError       — PIN wrong / account locked (when pin supplied).
        PermissionError — triggered by the SQLAlchemy immutability guard if
                          something attempts to UPDATE a Tier-2 row.
    """
    if qty <= 0:
        raise InventoryError("qty must be positive.")
    if len(reason.strip()) <= 10:
        raise InventoryError("reason must be more than 10 characters.")

    # --- 1. Lock the batch row (SELECT FOR UPDATE) -------------------------
    result = await session.execute(
        select(InventoryBatch)
        .where(InventoryBatch.batch_id == batch_id)
        .with_for_update()
    )
    batch: Optional[InventoryBatch] = result.scalar_one_or_none()
    if batch is None:
        raise InventoryError(f"Batch {batch_id!r} not found.")

    before = batch.qty_snapshot()

    # --- 2. Apply quantity change ------------------------------------------
    if movement_type == "HOLD":
        if qty > batch.available_qty:
            raise InventoryError(
                f"Cannot hold {qty}: only {batch.available_qty} available in batch {batch_id}."
            )
        batch.on_hold_qty += qty

    elif movement_type == "QA_RELEASE":
        if qty > batch.on_hold_qty:
            raise InventoryError(
                f"Cannot release {qty}: only {batch.on_hold_qty} on hold in batch {batch_id}."
            )
        batch.on_hold_qty -= qty

    elif movement_type == "DISPATCH":
        if qty > batch.available_qty:
            raise InventoryError(
                f"Cannot dispatch {qty}: only {batch.available_qty} available in batch {batch_id}."
            )
        batch.dispatched_qty += qty

    elif movement_type == "ADJUSTMENT":
        # Positive = add stock, negative = remove stock
        new_total = batch.total_qty + qty
        if new_total <= 0:
            raise InventoryError(
                f"ADJUSTMENT would reduce total_qty to {new_total} for batch {batch_id}."
            )
        batch.total_qty = new_total

    # Guard: available must remain >= 0 (the DB trigger also catches this)
    if batch.available_qty < 0:
        raise InventoryError(
            f"Operation would leave available_qty={batch.available_qty} for batch {batch_id}."
        )

    after = batch.qty_snapshot()
    batch.has_movements = True

    # --- 3. Write immutable StockMovement ---------------------------------
    movement_id = await _next_movement_id(session)
    movement = StockMovement(
        movement_id         = movement_id,
        batch_id            = batch_id,
        movement_type       = movement_type,
        qty_changed         = qty if movement_type != "ADJUSTMENT" else qty,
        before_qty_snapshot = before,
        after_qty_snapshot  = after,
        mandatory_reason    = reason.strip(),
        performer_id        = performer_id,
    )
    session.add(movement)

    # --- 4. Step-up PIN + AuditLog for GxP-critical movements -------------
    if pin is not None:
        if not signature_meaning:
            signature_meaning = f"{movement_type} of {qty} units from batch {batch_id}"
        await verify_step_up_pin(
            session,
            user_id           = performer_id,
            pin               = pin,
            action_reference  = movement_id,
            signature_meaning = signature_meaning,
        )

    await session.commit()
    await session.refresh(movement)
    return movement


# ---------------------------------------------------------------------------
# Deviation / PV ticket creation (also immutable Tier-2)
# ---------------------------------------------------------------------------

async def create_deviation(
    session:           AsyncSession,
    batch_id:          str,
    location_id:       str,
    excursion_details: dict,
    performer_id:      str,
    pin:               str,
) -> DeviationQMS:
    """
    Create an immutable deviation QMS ticket.
    Always requires step-up PIN (GxP-critical action).
    Automatically records excursion_exposure_minutes on the batch.
    """
    deviation_id = await _next_deviation_id(session)

    # Update excursion minutes on batch (mutable Tier-1 field)
    result = await session.execute(
        select(InventoryBatch)
        .where(InventoryBatch.batch_id == batch_id)
        .with_for_update()
    )
    batch: Optional[InventoryBatch] = result.scalar_one_or_none()
    if batch is None:
        raise InventoryError(f"Batch {batch_id!r} not found.")

    duration_min = excursion_details.get("duration_minutes", 0)
    batch.excursion_exposure_minutes += int(duration_min)

    deviation = DeviationQMS(
        deviation_id      = deviation_id,
        batch_id          = batch_id,
        location_id       = location_id,
        excursion_details = excursion_details,
        status            = "OPEN",
    )
    session.add(deviation)

    # Step-up PIN mandatory for deviation creation
    await verify_step_up_pin(
        session,
        user_id           = performer_id,
        pin               = pin,
        action_reference  = deviation_id,
        signature_meaning = f"QMS Deviation Creation for batch {batch_id}",
    )

    await session.commit()
    await session.refresh(deviation)
    return deviation


async def create_pv_case(
    session:               AsyncSession,
    product_id:            str,
    adverse_event_summary: str,
    reporter_id:           str,
) -> PVCase:
    """
    Create an immutable pharmacovigilance safety case.
    Does NOT require step-up PIN — PV cases are time-critical safety reports.
    """
    pv_id = await _next_pv_id(session)

    case = PVCase(
        pv_id                 = pv_id,
        product_id            = product_id,
        adverse_event_summary = adverse_event_summary.strip(),
        reporter_id           = reporter_id,
        status                = "OPEN",
    )
    session.add(case)
    await session.commit()
    await session.refresh(case)
    return case


# ---------------------------------------------------------------------------
# Read helpers (safe — no mutations)
# ---------------------------------------------------------------------------

async def get_batch(session: AsyncSession, batch_id: str) -> Optional[InventoryBatch]:
    result = await session.execute(
        select(InventoryBatch).where(InventoryBatch.batch_id == batch_id)
    )
    return result.scalar_one_or_none()


async def get_movement_history(
    session:  AsyncSession,
    batch_id: str,
    limit:    int = 50,
) -> list[StockMovement]:
    result = await session.execute(
        select(StockMovement)
        .where(StockMovement.batch_id == batch_id)
        .order_by(StockMovement.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_expiring_soon(
    session:        AsyncSession,
    warning_days:   int = 30,
    location_id:    Optional[str] = None,
) -> list[InventoryBatch]:
    from sqlalchemy import func as sqlfunc
    from datetime import date, timedelta

    cutoff = date.today() + timedelta(days=warning_days)
    q = (
        select(InventoryBatch)
        .where(InventoryBatch.expiry_date <= cutoff)
        .where(InventoryBatch.dispatched_qty < InventoryBatch.total_qty)
        .order_by(InventoryBatch.expiry_date)
    )
    if location_id:
        q = q.where(InventoryBatch.location_id == location_id)

    result = await session.execute(q)
    return list(result.scalars().all())
