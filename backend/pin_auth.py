try:
    from backend.security_guard import check_pin_lockout, record_pin_failure, clear_pin_failures
except ImportError:
    from security_guard import check_pin_lockout, record_pin_failure, clear_pin_failures
"""PIN hashing and verification — bcrypt primary, PBKDF2-SHA256 legacy fallback."""

import hashlib
import secrets
import bcrypt


def hash_pin_bcrypt(pin: str) -> str:
    """
    Hashes a 4-digit PIN using salted bcrypt (cost factor 12).
    Output format: $2b$12$<22-char salt><31-char hash>
    """
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(pin.encode("utf-8"), salt).decode("utf-8")


def verify_pin_hash(pin: str, user_doc: dict) -> bool:
    """
    Combined verification algorithm:
    1. Checks bcrypt hash ($2a$/$2b$/$2y$) with embedded salt.
    2. Falls back to legacy PBKDF2-HMAC-SHA256 (120,000 iterations + 16-byte hex salt)
       using constant-time comparison.
    """
    stored_hash = user_doc.get("pin_hash", "")
    if not stored_hash:
        return False

    # 1. Primary Algorithm: bcrypt
    if stored_hash.startswith("$2"):
        try:
            return bcrypt.checkpw(pin.encode("utf-8"), stored_hash.encode("utf-8"))
        except Exception:
            return False

    # 2. Legacy Fallback Algorithm: PBKDF2-HMAC-SHA256 (120,000 iterations)
    salt_hex = user_doc.get("pin_salt", "")
    if salt_hex:
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            pin.encode("utf-8"),
            bytes.fromhex(salt_hex),
            120_000,
        )
        return secrets.compare_digest(dk.hex(), stored_hash)

    return False


def verify_and_upgrade_on_login(pin: str, user_doc: dict) -> tuple[bool, dict]:
    """
    Verifies the PIN and returns Firestore field updates — automatically upgrading
    any legacy PBKDF2-SHA256 hash to bcrypt upon successful authentication.
    """
    if not verify_pin_hash(pin, user_doc):
        return False, {}

    updates = {
        "failed_attempts": 0,
        "locked_until": None,
        "lockout_until": None,
        "locked_until_utc": None,
    }
    if not user_doc.get("pin_hash", "").startswith("$2"):
        updates["pin_hash"] = hash_pin_bcrypt(pin)
        updates["pin_salt"] = None   # bcrypt embeds its salt; legacy field no longer needed

    return True, updates
