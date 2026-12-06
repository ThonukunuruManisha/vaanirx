"""
Google Cloud Logging structured log writer for VaaniRx.

Writes structured JSON logs to Cloud Logging under the log name
'vaanirx-gxp-events'. Falls back to local stdout when credentials
or the Cloud Logging API are not available (dev / CI).

Usage:
    from .cloud_logging_client import log as clog
    clog("SESSION_START", session_id="abc", operator="field_op")
"""

import os
import re
import threading
from datetime import datetime, timezone
from typing import Any, Dict, Optional

# ── PII masking patterns ──────────────────────────────────────────────────────
_PII_PATTERNS = [
    # 10-digit Indian mobile / 12–16-digit card numbers
    (re.compile(r'\b(\+91[\s-]?)?[6-9]\d{9}\b'),          '[PHONE_REDACTED]'),
    (re.compile(r'\b\d{12,16}\b'),                          '[NUM_REDACTED]'),
    # Aadhaar: XXXX-XXXX-XXXX or XXXXXXXXXXXX
    (re.compile(r'\b\d{4}[\s-]\d{4}[\s-]\d{4}\b'),        '[AADHAAR_REDACTED]'),
    # Email addresses
    (re.compile(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}'),
                                                             '[EMAIL_REDACTED]'),
    # PAN card: AAAAA9999A
    (re.compile(r'\b[A-Z]{5}[0-9]{4}[A-Z]\b'),            '[PAN_REDACTED]'),
]


def _mask_pii(text: str) -> str:
    """Replace known PII patterns with redaction tokens before logging."""
    if not text:
        return text
    for pattern, replacement in _PII_PATTERNS:
        text = pattern.sub(replacement, text)
    return text

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")
LOG_NAME   = "vaanirx-gxp-events"

_client     = None
_logger     = None
_ready      = False
_local_buffer: list = []   # stores last 50 entries for /api/logs/recent
_buffer_lock = threading.Lock()
MAX_BUFFER  = 50


def _init():
    global _client, _logger, _ready
    try:
        import google.cloud.logging as gcl
        _client = gcl.Client(project=PROJECT_ID)
        _logger = _client.logger(LOG_NAME)
        _ready  = True
        print(f"[CloudLogging] Logger ready → projects/{PROJECT_ID}/logs/{LOG_NAME}", flush=True)
    except Exception as e:
        print(f"[CloudLogging] Init failed (stdout fallback active): {e}", flush=True)


threading.Thread(target=_init, daemon=True).start()


def log(
    event_type: str,
    severity: str = "INFO",
    session_id: str = "",
    operator: str = "",
    language: str = "",
    batch_id: str = "",
    details: str = "",
    **extra: Any,
) -> None:
    """
    Write a structured log entry to Cloud Logging (or stdout if unavailable).
    Fire-and-forget — never blocks the request path.
    """
    now = datetime.now(timezone.utc).isoformat()

    entry: Dict[str, Any] = {
        "event_type": event_type,
        "severity":   severity,
        "session_id": session_id or "",
        "operator":   operator or "field_operator",
        "language":   language or "",
        "batch_id":   batch_id or "",
        "details":    _mask_pii((details or "")[:512]),
        "timestamp":  now,
        **{k: _mask_pii(str(v)) for k, v in extra.items()},
    }

    # Keep a rolling local buffer for the REST endpoint
    with _buffer_lock:
        _local_buffer.append(entry)
        if len(_local_buffer) > MAX_BUFFER:
            _local_buffer.pop(0)

    def _write():
        if _ready and _logger:
            try:
                _logger.log_struct(
                    entry,
                    severity=severity,
                    labels={
                        "app":      "vaanirx",
                        "operator": operator or "field_operator",
                        "batch":    batch_id or "",
                    },
                )
            except Exception as e:
                print(f"[CloudLogging] Write error: {e}", flush=True)
        else:
            sev = severity.ljust(8)
            print(f"[CloudLog:{sev}] {event_type} | session={session_id} op={operator} {details}", flush=True)

    threading.Thread(target=_write, daemon=True).start()


def get_recent_logs(limit: int = 30) -> list:
    """Return the most recent in-memory log entries (newest first)."""
    with _buffer_lock:
        return list(reversed(_local_buffer[-limit:]))


def is_ready() -> bool:
    return _ready
