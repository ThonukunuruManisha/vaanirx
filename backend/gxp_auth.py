"""
VaaniRx GxP Authentication Service
- PBKDF2-SHA256 PIN hashing (260 000 iterations, 32-byte random salt)
- Account lockout: exponential back-off after failed attempts
- Step-up PIN verification that writes to audit_log (21 CFR Part 11 §11.200)
"""

from __future__ import annotations

import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from .gxp_models import AuditLog, User

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
PBKDF2_ITERATIONS  = 260_000     # OWASP 2024 recommendation for PBKDF2-SHA256
PBKDF2_HASH_NAME   = "sha256"
SALT_BYTES         = 32          # 256-bit salt
MAX_FAILED_ATTEMPTS = 5
# Lockout duration in minutes: attempt 1-3 → 0, 4 → 15 min, 5+ → 60 min
_LOCKOUT_SCHEDULE: dict[int, int] = {4: 15, 5: 60}
DEFAULT_LOCKOUT_MINUTES = 60


# ---------------------------------------------------------------------------
# Hashing helpers
# ---------------------------------------------------------------------------

def _new_salt() -> str:
    """Generate a 32-byte random salt encoded as a 64-char hex string."""
    return secrets.token_hex(SALT_BYTES)  # 64 hex chars


def hash_pin(pin: str, salt: str) -> str:
    """
    Returns PBKDF2-SHA256 hash of `pin` using the given hex salt.
    Output is a 64-char hex string.
    """
    raw = hashlib.pbkdf2_hmac(
        PBKDF2_HASH_NAME,
        pin.encode("utf-8"),
        bytes.fromhex(salt),
        PBKDF2_ITERATIONS,
        dklen=32,
    )
    return raw.hex()


def verify_pin(pin: str, salt: str, stored_hash: str) -> bool:
    """Constant-time comparison to prevent timing attacks."""
    computed = hash_pin(pin, salt)
    return secrets.compare_digest(computed, stored_hash)


def create_pin_credentials(pin: str) -> tuple[str, str]:
    """Returns (salt_hex, hash_hex) for a new PIN."""
    salt = _new_salt()
    return salt, hash_pin(pin, salt)


# ---------------------------------------------------------------------------
# Account lockout helpers
# ---------------------------------------------------------------------------

def _lockout_duration(failed_attempts: int) -> Optional[timedelta]:
    minutes = _LOCKOUT_SCHEDULE.get(failed_attempts)
    if minutes is None and failed_attempts >= MAX_FAILED_ATTEMPTS:
        minutes = DEFAULT_LOCKOUT_MINUTES
    return timedelta(minutes=minutes) if minutes else None


def _is_locked_out(user: User) -> bool:
    if not user.lockout_until:
        return False
    return datetime.now(timezone.utc) < user.lockout_until


# ---------------------------------------------------------------------------
# Sequential ID generators (called inside DB transactions)
# ---------------------------------------------------------------------------

async def _next_audit_id(session: AsyncSession) -> str:
    result = await session.execute("SELECT nextval('seq_audit_log')")
    seq = result.scalar_one()
    return f"AUD-{seq}"


# ---------------------------------------------------------------------------
# Public auth API
# ---------------------------------------------------------------------------

class AuthError(Exception):
    """Raised by verify_step_up_pin with a user-facing reason."""
    def __init__(self, reason: str, lockout_until: Optional[datetime] = None):
        super().__init__(reason)
        self.lockout_until = lockout_until


async def authenticate_user(
    session:   AsyncSession,
    user_id:   str,
    pin:       str,
) -> User:
    """
    Verify a user's PIN for standard authentication.
    Increments failed_attempts on failure, applies lockout schedule.
    Resets failed_attempts to 0 on success.
    Raises AuthError with a reason string on any failure.
    """
    result = await session.execute(
        select(User).where(User.user_id == user_id)
    )
    user: Optional[User] = result.scalar_one_or_none()

    if user is None:
        raise AuthError("User not found.")

    if not user.is_active:
        raise AuthError("Account is deactivated. Contact your administrator.")

    if _is_locked_out(user):
        remaining = int((user.lockout_until - datetime.now(timezone.utc)).total_seconds() / 60)
        raise AuthError(
            f"Account locked. Try again in {remaining} minute(s).",
            lockout_until=user.lockout_until,
        )

    if not verify_pin(pin, user.pin_salt, user.pin_hash):
        new_attempts = user.failed_attempts + 1
        lockout_delta = _lockout_duration(new_attempts)
        lockout_ts = (datetime.now(timezone.utc) + lockout_delta) if lockout_delta else None

        await session.execute(
            update(User)
            .where(User.user_id == user_id)
            .values(failed_attempts=new_attempts, lockout_until=lockout_ts)
        )
        await session.commit()

        msg = f"Incorrect PIN. {MAX_FAILED_ATTEMPTS - new_attempts} attempt(s) remaining."
        if lockout_ts:
            mins = int(lockout_delta.total_seconds() / 60)
            msg = f"Incorrect PIN. Account locked for {mins} minute(s)."
        raise AuthError(msg, lockout_until=lockout_ts)

    # Success — reset counters
    await session.execute(
        update(User)
        .where(User.user_id == user_id)
        .values(failed_attempts=0, lockout_until=None)
    )
    await session.commit()
    await session.refresh(user)
    return user


async def verify_step_up_pin(
    session:           AsyncSession,
    user_id:           str,
    pin:               str,
    action_reference:  str,
    signature_meaning: str,
) -> AuditLog:
    """
    Step-up PIN verification for GxP-critical actions (batch hold, QA release).
    On success: writes an AuditLog entry and returns it.
    On failure: raises AuthError (same lockout rules as authenticate_user).

    Per 21 CFR Part 11 §11.200(a)(1): each electronic signature must be
    linked to its record and carry a "meaning" (reason for signing).
    """
    user = await authenticate_user(session, user_id, pin)

    audit_id = await _next_audit_id(session)
    entry = AuditLog(
        audit_id             = audit_id,
        operator_id          = user.user_id,
        action_reference_id  = action_reference,
        signature_meaning    = signature_meaning,
        step_up_pin_verified = True,
    )
    session.add(entry)
    await session.commit()
    await session.refresh(entry)
    return entry


async def admin_reset_pin(
    session:    AsyncSession,
    admin_id:   str,
    target_id:  str,
    new_pin:    str,
) -> None:
    """
    Admin-only PIN reset. Writes to admin_audit_log.
    The admin must already be authenticated before calling this.
    """
    from .gxp_models import AdminAuditLog

    result = await session.execute(select(User).where(User.user_id == target_id))
    target: Optional[User] = result.scalar_one_or_none()
    if target is None:
        raise AuthError(f"Target user {target_id!r} not found.")

    salt, pin_hash = create_pin_credentials(new_pin)

    await session.execute(
        update(User)
        .where(User.user_id == target_id)
        .values(
            pin_salt        = salt,
            pin_hash        = pin_hash,
            failed_attempts = 0,
            lockout_until   = None,
        )
    )

    # Governance log entry
    result_seq = await session.execute("SELECT nextval('seq_admin_audit_log')")
    admin_log_id = f"ADM-LOG-{result_seq.scalar_one()}"

    log = AdminAuditLog(
        admin_log_id   = admin_log_id,
        admin_id       = admin_id,
        action_type    = "PIN_RESET",
        target_id      = target_id,
        change_summary = {"action": "PIN_RESET", "reset_by": admin_id},
    )
    session.add(log)
    await session.commit()
