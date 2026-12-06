"""
VaaniRx GxP Database Models — PostgreSQL + SQLAlchemy 2.x
21 CFR Part 11 / ALCOA+ compliant schema

Tier 1 (Mutable):   SystemConfig, RolePrefix, City, Location, Product, User, InventoryBatch
Tier 2 (Immutable): StockMovement, AuditLog, AdminAuditLog, DeviationQMS, PVCase
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    Boolean, CheckConstraint, Column, Date, DateTime, Enum,
    ForeignKey, Index, Integer, Numeric, String, Text,
    UniqueConstraint, event, func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import relationship, validates

from .gxp_database import Base

# ── Enums ──────────────────────────────────────────────────────────────────────

MovementTypeEnum = Enum(
    "HOLD", "QA_RELEASE", "DISPATCH", "ADJUSTMENT",
    name="movement_type_enum", create_constraint=True
)

AdminActionEnum = Enum(
    "USER_CREATE", "PIN_RESET", "ACCOUNT_LOCKOUT",
    "LOCATION_UPDATE", "BATCH_CLOSE", "ROLE_CHANGE",
    name="admin_action_enum", create_constraint=True
)

TicketStatusEnum = Enum(
    "OPEN", "UNDER_REVIEW", "CLOSED",
    name="ticket_status_enum", create_constraint=True
)

RoleEnum = Enum(
    "field_operator", "medical_rep", "qa_lead", "safety_officer", "admin",
    name="role_enum", create_constraint=True
)


# ════════════════════════════════════════════════════════════════════════════════
# TIER 1 — MASTER & OPERATIONAL ENTITIES (Mutable via controlled workflows)
# ════════════════════════════════════════════════════════════════════════════════

class SystemConfig(Base):
    """Global system parameters and rules. One row per config_key."""
    __tablename__ = "system_config"

    config_key            = Column(String(100), primary_key=True)
    batch_prefix          = Column(String(10),  nullable=False, default="B-")
    expiry_warning_days   = Column(Integer,     nullable=False, default=30)
    allowed_units         = Column(ARRAY(String), nullable=False, default=list)
    batch_creator_roles   = Column(ARRAY(String), nullable=False, default=list)
    updated_at            = Column(DateTime(timezone=True), onupdate=func.now())
    updated_by            = Column(String(50), ForeignKey("users.user_id"), nullable=True)

    __table_args__ = (
        CheckConstraint("expiry_warning_days > 0", name="ck_expiry_warning_positive"),
    )


class RolePrefix(Base):
    """Maps organizational roles to auto-generated ID prefixes and UI routes."""
    __tablename__ = "role_prefixes"

    role_name        = Column(String(50),  primary_key=True)   # Operator, QA, Medical Rep, Admin
    id_prefix        = Column(String(10),  nullable=False, unique=True)  # OP-, QA-, MR-, ADM-
    workspace_route  = Column(String(200), nullable=False)

    __table_args__ = (
        CheckConstraint("id_prefix LIKE '%-%'", name="ck_prefix_has_dash"),
    )


class City(Base):
    """Master city codes used to construct structured location identifiers."""
    __tablename__ = "cities"

    city_code  = Column(String(10), primary_key=True)   # HYD, LKO, MAA, MDU
    city_name  = Column(String(100), nullable=False)

    locations  = relationship("Location", back_populates="city", lazy="select")


class Location(Base):
    """Cold-chain rooms, depots, and sales territories."""
    __tablename__ = "locations"

    location_id  = Column(String(50), primary_key=True)       # LOC-HYD-CR3
    city_code    = Column(String(10),  ForeignKey("cities.city_code"), nullable=False)
    display_name = Column(String(200), nullable=False)
    min_temp     = Column(Numeric(5, 2), nullable=False)
    max_temp     = Column(Numeric(5, 2), nullable=False)
    is_active    = Column(Boolean, nullable=False, default=True)

    city         = relationship("City", back_populates="locations")
    batches      = relationship("InventoryBatch", back_populates="location")

    __table_args__ = (
        CheckConstraint("min_temp < max_temp", name="ck_temp_range_valid"),
        CheckConstraint(
            "location_id LIKE 'LOC-%'",
            name="ck_location_id_prefix"
        ),
        Index("ix_locations_city_active", "city_code", "is_active"),
    )

    @validates("location_id")
    def validate_location_id(self, key, value):
        parts = value.split("-")
        if len(parts) < 3 or parts[0] != "LOC":
            raise ValueError(f"location_id must follow LOC-<CITY>-<CODE> format, got: {value!r}")
        return value


class Product(Base):
    """Master pharmaceutical product catalog."""
    __tablename__ = "products"

    product_id          = Column(String(50),    primary_key=True)   # PROD-INS-PEN
    name                = Column(String(200),   nullable=False)
    default_min_temp    = Column(Numeric(5, 2), nullable=False)
    default_max_temp    = Column(Numeric(5, 2), nullable=False)
    unit                = Column(String(20),    nullable=False)
    low_stock_threshold = Column(Integer,       nullable=False, default=50)

    batches  = relationship("InventoryBatch", back_populates="product")
    pv_cases = relationship("PVCase", back_populates="product")

    __table_args__ = (
        CheckConstraint("default_min_temp < default_max_temp", name="ck_product_temp_range"),
        CheckConstraint("low_stock_threshold >= 0",           name="ck_low_stock_nonneg"),
        CheckConstraint("product_id LIKE 'PROD-%'",           name="ck_product_id_prefix"),
    )


class User(Base):
    """Personnel accounts with PIN-based auth and lockout security."""
    __tablename__ = "users"

    user_id              = Column(String(50),  primary_key=True)   # OP-101, QA-202
    full_name            = Column(String(200), nullable=False)
    role                 = Column(RoleEnum,    nullable=False)
    assigned_location_ids = Column(ARRAY(String), nullable=False, default=list)
    preferred_language   = Column(String(50),  nullable=False, default="English")

    # PIN auth — PBKDF2-SHA256 (see gxp_auth.py)
    pin_salt             = Column(String(64),  nullable=False)
    pin_hash             = Column(String(128), nullable=False)

    # Account security
    is_active            = Column(Boolean,     nullable=False, default=True)
    failed_attempts      = Column(Integer,     nullable=False, default=0)
    lockout_until        = Column(DateTime(timezone=True), nullable=True)

    created_at           = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    movements_performed  = relationship("StockMovement", back_populates="performer",    foreign_keys="StockMovement.performer_id")
    audit_entries        = relationship("AuditLog",       back_populates="operator",    foreign_keys="AuditLog.operator_id")
    admin_actions        = relationship("AdminAuditLog",  back_populates="admin_user",  foreign_keys="AdminAuditLog.admin_id")
    pv_reports           = relationship("PVCase",         back_populates="reporter",    foreign_keys="PVCase.reporter_id")

    __table_args__ = (
        CheckConstraint("failed_attempts >= 0",     name="ck_failed_attempts_nonneg"),
        CheckConstraint("length(pin_salt) = 64",    name="ck_pin_salt_length"),
        CheckConstraint("length(pin_hash) >= 64",   name="ck_pin_hash_length"),
        Index("ix_users_role_active", "role", "is_active"),
    )


class InventoryBatch(Base):
    """
    Cold-chain batch tracking with real-time quantity states.
    available_qty is enforced via CHECK constraint: total - on_hold - reserved - dispatched.
    has_movements becomes True after first StockMovement — prevents core edits thereafter.
    """
    __tablename__ = "inventory_batches"

    batch_id                   = Column(String(30),    primary_key=True)   # B-2291
    product_id                 = Column(String(50),    ForeignKey("products.product_id"),  nullable=False)
    location_id                = Column(String(50),    ForeignKey("locations.location_id"), nullable=False)
    mfg_date                   = Column(Date,          nullable=False)
    expiry_date                = Column(Date,          nullable=False)
    req_min_temp               = Column(Numeric(5, 2), nullable=False)
    req_max_temp               = Column(Numeric(5, 2), nullable=False)
    total_qty                  = Column(Integer,       nullable=False)
    on_hold_qty                = Column(Integer,       nullable=False, default=0)
    reserved_qty               = Column(Integer,       nullable=False, default=0)
    dispatched_qty             = Column(Integer,       nullable=False, default=0)
    excursion_exposure_minutes = Column(Integer,       nullable=False, default=0)
    has_movements              = Column(Boolean,       nullable=False, default=False)
    created_at                 = Column(DateTime(timezone=True), server_default=func.now())
    updated_at                 = Column(DateTime(timezone=True), onupdate=func.now())

    product   = relationship("Product",   back_populates="batches")
    location  = relationship("Location",  back_populates="batches")
    movements = relationship("StockMovement", back_populates="batch")
    deviations = relationship("DeviationQMS", back_populates="batch")

    __table_args__ = (
        CheckConstraint("batch_id LIKE 'B-%'",             name="ck_batch_id_prefix"),
        CheckConstraint("total_qty > 0",                   name="ck_total_qty_positive"),
        CheckConstraint("on_hold_qty >= 0",                name="ck_on_hold_nonneg"),
        CheckConstraint("reserved_qty >= 0",               name="ck_reserved_nonneg"),
        CheckConstraint("dispatched_qty >= 0",             name="ck_dispatched_nonneg"),
        CheckConstraint("mfg_date < expiry_date",          name="ck_batch_dates_valid"),
        CheckConstraint("req_min_temp < req_max_temp",     name="ck_batch_temp_range"),
        CheckConstraint(
            "on_hold_qty + reserved_qty + dispatched_qty <= total_qty",
            name="ck_qty_sum_within_total"
        ),
        CheckConstraint(
            "excursion_exposure_minutes >= 0",
            name="ck_excursion_nonneg"
        ),
        Index("ix_inventory_product_location", "product_id", "location_id"),
        Index("ix_inventory_expiry", "expiry_date"),
    )

    @property
    def available_qty(self) -> int:
        return self.total_qty - self.on_hold_qty - self.reserved_qty - self.dispatched_qty

    def qty_snapshot(self) -> dict:
        return {
            "total_qty":      self.total_qty,
            "on_hold_qty":    self.on_hold_qty,
            "reserved_qty":   self.reserved_qty,
            "dispatched_qty": self.dispatched_qty,
            "available_qty":  self.available_qty,
        }


# ════════════════════════════════════════════════════════════════════════════════
# TIER 2 — GxP & AUDIT ENTITIES (Append-only / Immutable)
# Python-level guard: SQLAlchemy events raise on any UPDATE or DELETE attempt.
# Database-level guard: PostgreSQL triggers in gxp_migrations.sql enforce the same.
# ════════════════════════════════════════════════════════════════════════════════

class _ImmutableMixin:
    """
    Raises immediately if any ORM-level UPDATE or DELETE is attempted.
    Works in tandem with the PostgreSQL BEFORE UPDATE/DELETE triggers.
    """
    pass


def _block_update(mapper, connection, target):
    raise PermissionError(
        f"GxP VIOLATION: UPDATE on {target.__class__.__name__} is prohibited. "
        "Tier-2 records are append-only under 21 CFR Part 11 / ALCOA+."
    )


def _block_delete(mapper, connection, target):
    raise PermissionError(
        f"GxP VIOLATION: DELETE on {target.__class__.__name__} is prohibited. "
        "Tier-2 records are append-only under 21 CFR Part 11 / ALCOA+."
    )


def register_immutable(cls):
    """Decorator that wires SQLAlchemy before_update / before_delete events."""
    event.listen(cls, "before_update", _block_update)
    event.listen(cls, "before_delete", _block_delete)
    return cls


@register_immutable
class StockMovement(_ImmutableMixin, Base):
    """
    Immutable ledger of all inventory state changes.
    Sequential ID: MOV-10001, MOV-10002, …
    """
    __tablename__ = "stock_movements"

    movement_id          = Column(String(20),   primary_key=True)       # MOV-10001
    batch_id             = Column(String(30),   ForeignKey("inventory_batches.batch_id"), nullable=False)
    movement_type        = Column(MovementTypeEnum, nullable=False)
    qty_changed          = Column(Integer,      nullable=False)
    before_qty_snapshot  = Column(JSONB,        nullable=False)
    after_qty_snapshot   = Column(JSONB,        nullable=False)
    mandatory_reason     = Column(Text,         nullable=False)
    performer_id         = Column(String(50),   ForeignKey("users.user_id"), nullable=False)
    created_at           = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    batch     = relationship("InventoryBatch", back_populates="movements")
    performer = relationship("User",           back_populates="movements_performed", foreign_keys=[performer_id])

    __table_args__ = (
        CheckConstraint("movement_id LIKE 'MOV-%'",      name="ck_movement_id_prefix"),
        CheckConstraint("length(mandatory_reason) > 10", name="ck_reason_min_length"),
        CheckConstraint("qty_changed != 0",              name="ck_qty_changed_nonzero"),
        Index("ix_movements_batch_created", "batch_id", "created_at"),
        Index("ix_movements_performer",     "performer_id"),
    )


@register_immutable
class AuditLog(_ImmutableMixin, Base):
    """
    21 CFR Part 11 / ALCOA+ electronic signature log.
    Sequential ID: AUD-9001, AUD-9002, …
    """
    __tablename__ = "audit_log"

    audit_id              = Column(String(20),  primary_key=True)   # AUD-9001
    operator_id           = Column(String(50),  ForeignKey("users.user_id"), nullable=False)
    action_reference_id   = Column(String(100), nullable=False)     # e.g. MOV-10001 or DEV-2026-0412
    signature_meaning     = Column(String(500), nullable=False)     # "QA Batch Release Approval"
    step_up_pin_verified  = Column(Boolean,     nullable=False)
    created_at            = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    operator = relationship("User", back_populates="audit_entries", foreign_keys=[operator_id])

    __table_args__ = (
        CheckConstraint("audit_id LIKE 'AUD-%'",             name="ck_audit_id_prefix"),
        CheckConstraint("length(signature_meaning) > 5",     name="ck_sig_meaning_nonempty"),
        Index("ix_audit_operator_created", "operator_id", "created_at"),
        Index("ix_audit_reference",        "action_reference_id"),
    )


@register_immutable
class AdminAuditLog(_ImmutableMixin, Base):
    """
    Governance log for administrative actions (user creation, PIN resets, lockouts).
    Sequential ID: ADM-LOG-1001, ADM-LOG-1002, …
    """
    __tablename__ = "admin_audit_log"

    admin_log_id    = Column(String(20),   primary_key=True)   # ADM-LOG-1001
    admin_id        = Column(String(50),   ForeignKey("users.user_id"), nullable=False)
    action_type     = Column(AdminActionEnum, nullable=False)
    target_id       = Column(String(100),  nullable=False)      # user_id, location_id, etc.
    change_summary  = Column(JSONB,        nullable=False)
    created_at      = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    admin_user = relationship("User", back_populates="admin_actions", foreign_keys=[admin_id])

    __table_args__ = (
        CheckConstraint("admin_log_id LIKE 'ADM-LOG-%'", name="ck_admin_log_id_prefix"),
        Index("ix_admin_log_admin_created", "admin_id", "created_at"),
        Index("ix_admin_log_target",        "target_id"),
    )


@register_immutable
class DeviationQMS(_ImmutableMixin, Base):
    """
    Immutable quality deviation tickets generated from cold-room voice workflows.
    Sequential ID: DEV-YYYY-<SEQ>
    """
    __tablename__ = "deviations_qms"

    deviation_id      = Column(String(30),  primary_key=True)   # DEV-2026-0412
    batch_id          = Column(String(30),  ForeignKey("inventory_batches.batch_id"), nullable=False)
    location_id       = Column(String(50),  ForeignKey("locations.location_id"),      nullable=False)
    excursion_details = Column(JSONB,       nullable=False)      # {temp, duration_min, threshold}
    status            = Column(TicketStatusEnum, nullable=False, default="OPEN")
    created_at        = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    batch    = relationship("InventoryBatch", back_populates="deviations")
    location = relationship("Location")

    __table_args__ = (
        CheckConstraint("deviation_id LIKE 'DEV-%'", name="ck_deviation_id_prefix"),
        Index("ix_deviations_batch",   "batch_id"),
        Index("ix_deviations_status",  "status"),
        Index("ix_deviations_created", "created_at"),
    )


@register_immutable
class PVCase(_ImmutableMixin, Base):
    """
    Immutable pharmacovigilance safety tickets.
    Sequential ID: PV-YYYY-<SEQ>
    """
    __tablename__ = "pv_cases"

    pv_id                 = Column(String(30),  primary_key=True)   # PV-2026-0023
    product_id            = Column(String(50),  ForeignKey("products.product_id"), nullable=False)
    adverse_event_summary = Column(Text,        nullable=False)
    reporter_id           = Column(String(50),  ForeignKey("users.user_id"),       nullable=False)
    status                = Column(TicketStatusEnum, nullable=False, default="OPEN")
    created_at            = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    product  = relationship("Product",  back_populates="pv_cases")
    reporter = relationship("User",     back_populates="pv_reports", foreign_keys=[reporter_id])

    __table_args__ = (
        CheckConstraint("pv_id LIKE 'PV-%'",                    name="ck_pv_id_prefix"),
        CheckConstraint("length(adverse_event_summary) > 10",   name="ck_pv_summary_nonempty"),
        Index("ix_pv_product_created", "product_id", "created_at"),
        Index("ix_pv_status",          "status"),
    )
