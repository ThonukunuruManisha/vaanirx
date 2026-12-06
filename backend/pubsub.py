"""
Google Cloud Pub/Sub — async event fanout for VaaniRx.

Topics:
  vaanirx-qa-alerts      — QA alert notifications (deviation opened, hold placed)
  vaanirx-ae-reports     — Adverse event case drafts needing PV triage
  vaanirx-change-requests — Change requests needing QA approval

Subscribers consume these topics to fan out to:
  - Email / SMS notifications
  - Jira / ServiceNow ticket creation
  - Salesforce CRM updates
  - BigQuery audit stream
"""

import os
import json
import threading
from datetime import datetime, timezone
from typing import Dict, Any, Optional

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")

TOPICS = {
    "qa_alerts":       "vaanirx-qa-alerts",
    "ae_reports":      "vaanirx-ae-reports",
    "change_requests": "vaanirx-change-requests",
    "audit_events":    "vaanirx-audit-events",
}

_publisher = None
_ready     = False


def _init():
    global _publisher, _ready
    try:
        from google.cloud import pubsub_v1
        _publisher = pubsub_v1.PublisherClient()
        # Ensure topics exist
        for topic_id in TOPICS.values():
            topic_path = _publisher.topic_path(PROJECT_ID, topic_id)
            try:
                _publisher.create_topic(request={"name": topic_path})
                print(f"[Pub/Sub] Created topic: {topic_id}", flush=True)
            except Exception:
                pass  # Already exists
        _ready = True
        print(f"[Pub/Sub] Publisher ready. Topics: {list(TOPICS.values())}", flush=True)
    except Exception as e:
        print(f"[Pub/Sub] Init failed (fire-and-forget disabled): {e}", flush=True)


threading.Thread(target=_init, daemon=True).start()


def publish(topic_key: str, data: Dict[str, Any], attributes: Optional[Dict[str, str]] = None) -> Optional[str]:
    """
    Publish a message to a Pub/Sub topic. Fire-and-forget in a background thread.
    topic_key: one of "qa_alerts", "ae_reports", "change_requests", "audit_events"
    Returns the message ID string, or None if publishing failed.
    """
    if not _ready or not _publisher:
        return None

    topic_id  = TOPICS.get(topic_key, topic_key)
    topic_path = _publisher.topic_path(PROJECT_ID, topic_id)

    payload = {**data, "published_at": datetime.now(timezone.utc).isoformat()}
    message_bytes = json.dumps(payload).encode("utf-8")
    attrs = {k: str(v) for k, v in (attributes or {}).items()}

    def _do_publish():
        try:
            future = _publisher.publish(topic_path, data=message_bytes, **attrs)
            msg_id = future.result(timeout=10)
            print(f"[Pub/Sub] Published to '{topic_id}': msg_id={msg_id}", flush=True)
        except Exception as e:
            print(f"[Pub/Sub] Publish error on '{topic_id}': {e}", flush=True)

    threading.Thread(target=_do_publish, daemon=True).start()
    return "pending"


def publish_qa_alert(alert_data: Dict[str, Any]) -> None:
    """Publish a QA alert (deviation opened, batch on hold) for async fanout."""
    publish("qa_alerts", alert_data, attributes={
        "severity":  alert_data.get("severity", "HIGH"),
        "batch_id":  alert_data.get("batch_id", ""),
        "recipient": alert_data.get("recipient", "qa_lead"),
    })


def publish_ae_report(ae_data: Dict[str, Any]) -> None:
    """Publish a pharmacovigilance AE case draft for PV triage inbox."""
    publish("ae_reports", ae_data, attributes={
        "case_id":  ae_data.get("case_id", ""),
        "product":  ae_data.get("product", ""),
        "priority": ae_data.get("safety_priority", "STANDARD"),
    })


def publish_change_request(cr_data: Dict[str, Any]) -> None:
    """Publish a change request for QA Lead approval fanout."""
    publish("change_requests", cr_data, attributes={
        "request_id":  cr_data.get("request_id", ""),
        "status":      cr_data.get("status", "PENDING_QA_APPROVAL"),
        "change_type": cr_data.get("change_type", ""),
    })


def publish_audit_event(audit_data: Dict[str, Any]) -> None:
    """Publish a GxP audit event to the audit stream topic."""
    publish("audit_events", audit_data, attributes={
        "action":   audit_data.get("action", ""),
        "batch_id": audit_data.get("batch_id", ""),
    })
