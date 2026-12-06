"""
Sync-safe user lookup for tools.py / enterprise.py.

Fetches role-keyed display names from the GxP users table on first call,
caches them in-process, and falls back to defaults if the DB is unreachable.
"""

from __future__ import annotations

import asyncio
from functools import lru_cache
from typing import Optional

_DEFAULTS: dict[str, str] = {
    "qa_lead":        "QA Lead Officer",
    "safety_officer": "Safety Officer",
    "medical_rep":    "Medical Rep",
    "field_operator": "Field Operator",
    "admin":          "Admin",
    "it_infra":       "IT Infra",
}

_cache: dict[str, str] = {}
_loaded = False


async def _load_from_db() -> None:
    global _loaded
    try:
        from .gxp_database import AsyncSessionLocal
        from .gxp_models import User
        from sqlalchemy import select

        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(User.role, User.full_name)
                .where(User.is_active.is_(True))
                .order_by(User.created_at)
            )
            rows = result.all()
            # Keep first active user per role
            seen: set[str] = set()
            for role, full_name in rows:
                if role not in seen:
                    _cache[role] = full_name
                    seen.add(role)
    except Exception as e:
        print(f"[GxP UserLookup] DB unavailable, using defaults: {e}")
    finally:
        _loaded = True


def _ensure_loaded() -> None:
    global _loaded
    if _loaded:
        return
    try:
        loop = asyncio.get_running_loop()
        # Already inside an async context — schedule as background task
        loop.create_task(_load_from_db())
    except RuntimeError:
        # No running loop — run synchronously via new loop
        asyncio.run(_load_from_db())


def get_user_by_role(role: str, fallback: Optional[str] = None) -> str:
    """
    Return the full_name of the first active user with the given role.
    Falls back to `fallback` if provided, otherwise uses built-in defaults.
    Thread-safe read; DB load happens once per process lifetime.
    """
    _ensure_loaded()
    if role in _cache:
        return _cache[role]
    return fallback or _DEFAULTS.get(role, role)


def get_qa_lead(fallback: str = "QA Lead Officer") -> str:
    return get_user_by_role("qa_lead", fallback)


def get_safety_officer(fallback: str = "Safety Officer") -> str:
    return get_user_by_role("safety_officer", fallback)


def get_it_infra(fallback: str = "IT Infra") -> str:
    # IT Infra is not a GxP DB role — returns fallback directly
    return _cache.get("it_infra", fallback)
