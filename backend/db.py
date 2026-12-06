"""Firestore Database Connector and Auto-Seeding for VaaniRx."""

import hashlib
import os
import secrets
from datetime import datetime, timezone
from google.cloud import firestore
from dotenv import load_dotenv
from .pin_auth import hash_pin_bcrypt, verify_and_upgrade_on_login

load_dotenv()

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")

_db = None

def get_db() -> firestore.Client:
    global _db
    if _db is None:
        _db = firestore.Client(project=PROJECT_ID)
    return _db

def init_and_seed_db():
    """Seeds initial mock data in Firestore if empty."""
    db = get_db()
    
    # 1. Seed Batches
    batches_ref = db.collection("batches")
    b2291_doc = batches_ref.document("B-2291").get()
    if not b2291_doc.exists:
        print("[Firestore] Seeding Batch B-2291...")
        batches_ref.document("B-2291").set({
            "batch_id": "B-2291",
            "product": "Insulin Glargine Pens",
            "hub": "Hyderabad",
            "storage": "2-8°C",
            "status": "RELEASED",
            "quantity": 4200,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "mfg_date": "2026-01-15",
            "exp_date": "2027-01-14",
            "active_excursions": []
        })
    
    # 2. Seed Stock Records for Lucknow, Hyderabad, Chennai
    stock_ref = db.collection("inventory")
    initial_stock = [
        {
            "id": "INV-HYD-01",
            "hub": "Hyderabad",
            "product": "Insulin Glargine Pens",
            "batch_id": "B-2291",
            "quantity": 4200,
            "status": "AVAILABLE",
            "storage_temp": "4.2°C"
        },
        {
            "id": "INV-LKO-01",
            "hub": "Lucknow",
            "product": "Insulin Glargine Pens",
            "batch_id": "B-2104",
            "quantity": 1850,
            "status": "AVAILABLE",
            "storage_temp": "3.8°C"
        },
        {
            "id": "INV-MAA-01",
            "hub": "Chennai",
            "product": "Insulin Glargine Pens",
            "batch_id": "B-2240",
            "quantity": 3100,
            "status": "AVAILABLE",
            "storage_temp": "4.5°C"
        }
    ]
    for item in initial_stock:
        doc = stock_ref.document(item["id"]).get()
        if not doc.exists:
            print(f"[Firestore] Seeding Stock {item['id']} for {item['hub']}...")
            stock_ref.document(item["id"]).set(item)

    # 3. Seed Historical Deviations
    deviations_ref = db.collection("deviations")
    dev0388 = deviations_ref.document("DEV-0388").get()
    if not dev0388.exists:
        print("[Firestore] Seeding Historical Precedent DEV-0388...")
        deviations_ref.document("DEV-0388").set({
            "id": "DEV-0388",
            "year": 2025,
            "batch_id": "B-1892",
            "product": "Insulin Glargine Pens",
            "title": "Historical Precedent: Insulin Glargine Excursion (9.2°C for 45 mins)",
            "summary": "Cold room sensor failure at Hyderabad hub. Lot evaluated per STB-114 and released with QA sign-off.",
            "status": "CLOSED_RELEASED",
            "qa_reviewer": "Lead QA Officer",
            "closed_at": "2025-03-22T14:30:00Z"
        })

    # 4. Seed Audit log initial entries if empty
    audit_ref = db.collection("audit_logs")
    audit_docs = list(audit_ref.limit(1).stream())
    if not audit_docs:
        print("[Firestore] Seeding Initial Audit Log...")
        audit_ref.document("Audit-INIT").set({
            "audit_id": "Audit #A001",
            "action": "SYSTEM_INITIALIZED",
            "operator": "VaaniRx GxP Engine",
            "batch_id": "SYSTEM",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "alcoa_plus_compliant": True,
            "details": "Initial system cold-chain baseline calibrated for 2-8°C biologics."
        })
    # 5. Seed Users (demo credentials — only if users collection is empty)
    users_ref = db.collection("users")
    existing = list(users_ref.limit(1).stream())
    if not existing:
        print("[Firestore] Seeding demo users...")
        demo_users = [
            {"user_id": "OP-101", "full_name": "Ravi Kumar",     "role": "field_operator",  "pin": "1234", "preferred_language": "Telugu",  "assigned_location_ids": ["LOC-HYD-04"], "is_active": True},
            {"user_id": "QA-202", "full_name": "Priya Sharma",   "role": "qa_lead",         "pin": "2345", "preferred_language": "Hindi",   "assigned_location_ids": ["LOC-HYD-04", "LOC-LKO-02"], "is_active": True},
            {"user_id": "MR-303", "full_name": "Arjun Nair",     "role": "medical_rep",     "pin": "3456", "preferred_language": "English", "assigned_location_ids": [], "is_active": True},
            {"user_id": "SO-404", "full_name": "Meena Krishnan", "role": "safety_officer",  "pin": "4567", "preferred_language": "Tamil",   "assigned_location_ids": [], "is_active": True},
            {"user_id": "ADM-001","full_name": "Admin User",     "role": "admin",            "pin": "9999", "preferred_language": "English", "assigned_location_ids": [], "is_active": True},
        ]
        for u in demo_users:
            pin = u.pop("pin")
            u["pin_hash"] = hash_pin_bcrypt(pin)
            u["pin_salt"] = None   # bcrypt embeds its salt
            u["failed_attempts"] = 0
            u["lockout_until"] = None
            u["created_at"] = datetime.now(timezone.utc).isoformat()
            users_ref.document(u["user_id"]).set(u)
            print(f"[Firestore] Seeded user {u['user_id']} ({u['full_name']})")

    # 6. Migrate inventory_batches — back-fill missing qty fields
    _migrate_inventory_batches(db)

    print("[Firestore] Database verification & seeding complete.")


# ─────────────────────────────────────────────────────────────────────────────
# Auth helpers — Firestore-backed PIN auth
# ─────────────────────────────────────────────────────────────────────────────

def _hash_pin(pin: str, salt: str = "") -> tuple[str, str]:
    """PBKDF2-SHA256 · 120 000 iterations · 16-byte salt (matches original schema)."""
    if not salt:
        salt = secrets.token_hex(16)   # 32 hex chars = 16 bytes
    h = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), bytes.fromhex(salt), 120_000)
    return salt, h.hex()


def authenticate_user_firestore(user_id: str, pin: str) -> dict:
    """
    Verify user_id + PIN against the Firestore users collection.
    Handles both schema variants:
      - New schema:  role, lockout_until
      - Legacy schema: role_name, locked_until_utc
    Returns the normalised user dict on success.
    Raises ValueError with a user-facing message on failure.
    """
    from datetime import datetime as _dt, timedelta, timezone as _tz
    db = get_db()
    doc = db.collection("users").document(user_id.strip()).get()
    if not doc.exists:
        raise ValueError("User not found.")
    u = doc.to_dict()
    if not u.get("is_active", True):
        raise ValueError("Account is deactivated. Contact your administrator.")

    # Lockout check — support both field names
    lockout_raw = u.get("lockout_until") or u.get("locked_until_utc")
    if lockout_raw:
        now = _dt.now(_tz.utc)
        if isinstance(lockout_raw, str):
            lockout_dt = _dt.fromisoformat(lockout_raw)
        else:
            lockout_dt = lockout_raw
        if lockout_dt.tzinfo is None:
            lockout_dt = lockout_dt.replace(tzinfo=_tz.utc)
        if now < lockout_dt:
            remaining = max(1, int((lockout_dt - now).total_seconds() / 60))
            raise ValueError(f"Account locked. Try again in {remaining} minute(s).")

    # PIN check — bcrypt primary, PBKDF2 legacy fallback; auto-upgrades on success
    ok, upgrade_fields = verify_and_upgrade_on_login(pin.strip(), u)
    if not ok:
        attempts = u.get("failed_attempts", 0) + 1
        lockout_iso = None
        if attempts >= 5:
            lockout_iso = (_dt.now(_tz.utc) + timedelta(minutes=60)).isoformat()
        elif attempts >= 4:
            lockout_iso = (_dt.now(_tz.utc) + timedelta(minutes=15)).isoformat()
        db.collection("users").document(user_id.strip()).update({
            "failed_attempts": attempts,
            "lockout_until": lockout_iso,
            "locked_until_utc": lockout_iso,
        })
        if lockout_iso:
            mins = 60 if attempts >= 5 else 15
            raise ValueError(f"Incorrect PIN. Account locked for {mins} minute(s).")
        raise ValueError(f"Incorrect PIN. {max(0, 5 - attempts)} attempt(s) remaining.")

    # Success — reset counters + apply any hash upgrade (PBKDF2 → bcrypt)
    db.collection("users").document(user_id.strip()).update(upgrade_fields)

    # Normalise role field — legacy uses role_name
    if "role" not in u:
        u["role"] = _normalise_role(u.get("role_name", "field_operator"))
    # Normalise user_id
    if "user_id" not in u:
        u["user_id"] = user_id.strip()
    return u


_ROLE_NAME_MAP = {
    "system admin": "admin",
    "admin": "admin",
    "qa shift supervisor": "qa_lead",
    "qa lead": "qa_lead",
    "qa_lead": "qa_lead",
    "cold room associate": "field_operator",
    "field operator": "field_operator",
    "field_operator": "field_operator",
    "field medical representative (mr)": "medical_rep",
    "medical rep": "medical_rep",
    "medical_rep": "medical_rep",
    "safety officer": "safety_officer",
    "safety_officer": "safety_officer",
}

def _normalise_role(role_name: str) -> str:
    return _ROLE_NAME_MAP.get(role_name.lower().strip(), "field_operator")


def _migrate_inventory_batches(db=None):
    """
    Back-fills qty fields on existing inventory_batches docs that pre-date the
    new schema. Also patches location_id and status if missing.
    Safe to run on every startup — only touches docs that actually need it.
    """
    if db is None:
        db = get_db()
    migrated = []
    for doc in db.collection("inventory_batches").stream():
        b = doc.to_dict()
        bid = doc.id
        patch: dict = {}

        # qty fields — derive from legacy 'quantity' field if present
        legacy_qty = b.get("quantity", 0)
        if "available_qty" not in b:
            patch["available_qty"] = b.get("qty_available", legacy_qty)
        if "qty_available" not in b:
            patch["qty_available"] = legacy_qty
        if "qty_received" not in b:
            patch["qty_received"] = b.get("qty_available", legacy_qty)
        if "qty_reserved" not in b:
            patch["qty_reserved"] = 0
        if "qty_dispatched" not in b:
            patch["qty_dispatched"] = 0
        if "qty_on_hold" not in b:
            patch["qty_on_hold"] = 0

        # status normalisation — legacy used "RELEASED", "ON HOLD", etc.
        raw_status = b.get("status", "RELEASED")
        normalised = raw_status.replace(" ", "_").upper()
        if normalised != raw_status:
            patch["status"] = normalised

        # location_id — derive from legacy hub/city field if missing
        if "location_id" not in b:
            hub = (b.get("hub") or b.get("location") or b.get("city_name") or b.get("city") or "").strip()
            city_map = {
                "Hyderabad": "HYD", "Lucknow": "LKO", "Chennai": "MAA",
                "Madurai": "MDU",   "Bengaluru": "BLR", "Bangalore": "BLR",
                "Delhi": "DEL",     "Mumbai": "MUM",    "Pune": "PNQ",
            }
            city_code = city_map.get(hub, "")
            if city_code:
                locs = list(db.collection("locations").where("city_code", "==", city_code).limit(1).stream())
                if locs:
                    patch["location_id"] = locs[0].id
                else:
                    patch["location_id"] = f"LOC-{city_code}-01"
            else:
                patch["location_id"] = f"LOC-UNKNOWN-01"

        # hub — ensure a human-readable hub field always exists on the doc
        # so _hub_name() can fall back to batch.get("hub") even when
        # location_id doesn't resolve to a known locations doc
        if "hub" not in b or not b.get("hub"):
            existing_loc_id = b.get("location_id") or patch.get("location_id", "")
            # Try to decode city code from location_id (LOC-HYD-01 → HYD → Hyderabad)
            _code_to_city = {
                "HYD": "Hyderabad", "LKO": "Lucknow", "MAA": "Chennai",
                "MDU": "Madurai",   "BLR": "Bengaluru", "DEL": "Delhi",
                "MUM": "Mumbai",    "PNQ": "Pune",
            }
            parts = existing_loc_id.upper().split("-")
            if len(parts) >= 2 and parts[1] in _code_to_city:
                patch["hub"] = _code_to_city[parts[1]]
            elif b.get("location") or b.get("city_name") or b.get("city"):
                patch["hub"] = b.get("location") or b.get("city_name") or b.get("city")

        # product_id — map from legacy product name if missing
        if "product_id" not in b:
            prod_name = (b.get("product") or "").lower()
            if "insulin" in prod_name:
                patch["product_id"] = "PROD-INS-PEN"
                patch["product_name"] = "Insulin Glargine Pens"
            elif "rabies" in prod_name:
                patch["product_id"] = "PROD-RAB-VAC"
                patch["product_name"] = "Rabies Vaccine"
            elif "adalimumab" in prod_name or "adalim" in prod_name:
                patch["product_id"] = "PROD-ADA-SYR"
                patch["product_name"] = "Adalimumab Syringe"
            else:
                patch["product_id"] = "PROD-UNKNOWN"
                patch["product_name"] = b.get("product", "Unknown Product")

        # batch_id field — ensure it matches the doc id
        if "batch_id" not in b:
            patch["batch_id"] = bid

        if patch:
            patch["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
            db.collection("inventory_batches").document(bid).update(patch)
            migrated.append(bid)
            print(f"[Migrate] inventory_batches/{bid} patched: {list(patch.keys())}")

    if migrated:
        print(f"[Migrate] Patched {len(migrated)} inventory_batches doc(s): {migrated}")
    else:
        print("[Migrate] inventory_batches — all docs already up-to-date.")

    # Also back-fill city_code/unique_code on legacy location docs
    for doc in db.collection("locations").stream():
        loc = doc.to_dict()
        lid = doc.id
        patch = {}
        if "city_code" not in loc or "unique_code" not in loc:
            parts = lid.split("-")
            if len(parts) == 3 and parts[0] == "LOC":
                patch["city_code"] = parts[1]
                patch["unique_code"] = parts[2]
                patch["location_id"] = lid
        if "location_name" not in loc:
            patch["location_name"] = loc.get("name") or loc.get("hub") or lid
        if "location_type" not in loc:
            patch["location_type"] = "Cold Room"
        if patch:
            db.collection("locations").document(lid).update(patch)
            print(f"[Migrate] locations/{lid} patched: {list(patch.keys())}")


def reset_demo_data():
    """Resets Batch B-2291 to RELEASED and clears active excursion deviations for clean demo resets."""
    db = get_db()
    db.collection("batches").document("B-2291").update({
        "status": "RELEASED",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "active_excursions": []
    })
    # Delete DEV-2026-0412 if exists
    dev_ref = db.collection("deviations").document("DEV-2026-0412")
    if dev_ref.get().exists:
        dev_ref.delete()
    return {"status": "RESET_SUCCESS", "message": "Demo data reset: Batch B-2291 is RELEASED"}
