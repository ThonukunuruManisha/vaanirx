"""BigQuery KPI event logger for VaaniRx."""

import os
import re
import threading
from datetime import datetime, timezone
from typing import Dict, Any

_PII_PATTERNS = [
    (re.compile(r'\b(\+91[\s-]?)?[6-9]\d{9}\b'),          '[PHONE_REDACTED]'),
    (re.compile(r'\b\d{12,16}\b'),                          '[NUM_REDACTED]'),
    (re.compile(r'\b\d{4}[\s-]\d{4}[\s-]\d{4}\b'),        '[AADHAAR_REDACTED]'),
    (re.compile(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}'),
                                                             '[EMAIL_REDACTED]'),
]

def _mask_pii(text: str) -> str:
    if not text:
        return text
    for pattern, replacement in _PII_PATTERNS:
        text = pattern.sub(replacement, text)
    return text

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")
DATASET = "vaanirx_kpis"
TABLE = "events"

_client = None
_table_ref = None
_ready = False


def _init():
    global _client, _table_ref, _ready
    try:
        from google.cloud import bigquery
        _client = bigquery.Client(project=PROJECT_ID)
        full_table = f"{PROJECT_ID}.{DATASET}.{TABLE}"

        # Ensure dataset exists
        ds = bigquery.Dataset(f"{PROJECT_ID}.{DATASET}")
        ds.location = "US"
        try:
            _client.create_dataset(ds, exists_ok=True)
        except Exception:
            pass

        # Ensure table exists with schema
        schema = [
            bigquery.SchemaField("event_type",    "STRING",    mode="REQUIRED"),
            bigquery.SchemaField("session_id",    "STRING",    mode="NULLABLE"),
            bigquery.SchemaField("operator",      "STRING",    mode="NULLABLE"),
            bigquery.SchemaField("language",      "STRING",    mode="NULLABLE"),
            bigquery.SchemaField("batch_id",      "STRING",    mode="NULLABLE"),
            bigquery.SchemaField("latency_ms",    "INTEGER",   mode="NULLABLE"),
            bigquery.SchemaField("tool_name",     "STRING",    mode="NULLABLE"),
            bigquery.SchemaField("details",       "STRING",    mode="NULLABLE"),
            bigquery.SchemaField("ts",            "TIMESTAMP", mode="REQUIRED"),
        ]
        table = bigquery.Table(full_table, schema=schema)
        try:
            _client.create_table(table, exists_ok=True)
        except Exception:
            pass

        _table_ref = full_table
        _ready = True
        print(f"[BigQuery] Logger ready → {full_table}", flush=True)
    except Exception as e:
        print(f"[BigQuery] Init failed (logging disabled): {e}", flush=True)


# Init in background so startup is non-blocking
threading.Thread(target=_init, daemon=True).start()


def log_event(
    event_type: str,
    session_id: str = "",
    operator: str = "",
    language: str = "",
    batch_id: str = "",
    latency_ms: int = None,
    tool_name: str = "",
    details: str = "",
):
    """Fire-and-forget BigQuery insert. Never blocks the request path."""
    if not _ready:
        return

    row = {
        "event_type":  event_type,
        "session_id":  session_id or "",
        "operator":    operator or "field_operator",
        "language":    language or "",
        "batch_id":    batch_id or "",
        "latency_ms":  latency_ms,
        "tool_name":   tool_name or "",
        "details":     _mask_pii((details or "")[:1024]),
        "ts":          datetime.now(timezone.utc).isoformat(),
    }

    def _insert():
        try:
            errors = _client.insert_rows_json(_table_ref, [row])
            if errors:
                print(f"[BigQuery] Insert errors: {errors}", flush=True)
        except Exception as e:
            print(f"[BigQuery] Insert failed: {e}", flush=True)

    threading.Thread(target=_insert, daemon=True).start()
