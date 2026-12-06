"""
Enterprise Systems — mocked integrations for VaaniRx demo.

Covers the four systems on the tech stack slide:
  1. WMS / AlloyDB      — Warehouse Management System inventory & holds
  2. Jira / ServiceNow  — IT ticket & change-request tracking
  3. Salesforce CRM     — Pharma rep visit logs & medical affairs cases
  4. PV Case DB         — Pharmacovigilance adverse-event case store
"""

import os
from datetime import datetime, timezone
from .gxp_user_lookup import get_qa_lead, get_safety_officer, get_it_infra

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")

# ─────────────────────────────────────────────────────────────────────────────
# 1. WMS / AlloyDB — mock warehouse management data
# ─────────────────────────────────────────────────────────────────────────────

MOCK_WMS_HOLDS = [
    {
        "hold_id": "WMS-HOLD-2291-01",
        "batch_id": "B-2291",
        "product": "Insulin Glargine Pens (100 IU/mL)",
        "hub": "Hyderabad Cold-Chain Hub HYD-04",
        "quantity_held": 4200,
        "reason": "Cold-chain excursion 9.2°C × 45 min — awaiting QA release",
        "initiated_by": "VaaniRx Voice Agent",
        "status": "ON_HOLD",
        "alloydb_table": "batch_holds",
        "created_at": "2026-01-15T06:30:00Z",
    },
    {
        "hold_id": "WMS-HOLD-2290-01",
        "batch_id": "B-2290",
        "product": "Insulin Glargine Pens (100 IU/mL)",
        "hub": "Lucknow Distribution Centre LKO-02",
        "quantity_held": 1850,
        "reason": "Routine QA sample verification pending",
        "initiated_by": f"QA Officer — {get_qa_lead()}",
        "status": "PENDING_RELEASE",
        "alloydb_table": "batch_holds",
        "created_at": "2026-01-14T14:00:00Z",
    },
]

MOCK_WMS_INVENTORY = [
    {"hub": "Hyderabad HYD-04",  "batch_id": "B-2291", "product": "Insulin Glargine Pens", "quantity": 4200, "temp_zone": "2–8°C", "status": "ON_HOLD"},
    {"hub": "Hyderabad HYD-04",  "batch_id": "B-2290", "product": "Insulin Glargine Pens", "quantity": 1500, "temp_zone": "2–8°C", "status": "RELEASED"},
    {"hub": "Lucknow LKO-02",    "batch_id": "B-2290", "product": "Insulin Glargine Pens", "quantity": 1850, "temp_zone": "2–8°C", "status": "PENDING_RELEASE"},
    {"hub": "Chennai CHN-01",    "batch_id": "B-2289", "product": "Insulin Glargine Pens", "quantity": 3100, "temp_zone": "2–8°C", "status": "RELEASED"},
]


def get_wms_holds(batch_id: str = "") -> list:
    if batch_id:
        return [h for h in MOCK_WMS_HOLDS if batch_id.upper() in h["batch_id"]]
    return MOCK_WMS_HOLDS


def get_wms_inventory(hub: str = "") -> list:
    if hub:
        return [i for i in MOCK_WMS_INVENTORY if hub.lower() in i["hub"].lower()]
    return MOCK_WMS_INVENTORY


def place_wms_hold(batch_id: str, reason: str, quantity: int = 0) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    hold_id = f"WMS-HOLD-{batch_id.replace('-','')}-{now[11:13]}{now[14:16]}"
    record = {
        "hold_id": hold_id,
        "batch_id": batch_id.upper(),
        "product": "Insulin Glargine Pens",
        "quantity_held": quantity or 0,
        "reason": reason,
        "initiated_by": "VaaniRx Voice Agent",
        "status": "ON_HOLD",
        "alloydb_table": "batch_holds",
        "created_at": now,
    }
    MOCK_WMS_HOLDS.append(record)
    return record


# ─────────────────────────────────────────────────────────────────────────────
# 2. Jira / ServiceNow — mock tickets
# ─────────────────────────────────────────────────────────────────────────────

MOCK_TICKETS = [
    {
        "ticket_id": "VAANI-1042",
        "system": "Jira",
        "type": "QMS Deviation",
        "summary": "Cold-chain excursion B-2291 — SOP-QA-017 §6.2 investigation",
        "linked_deviation": "DEV-2026-0412",
        "priority": "HIGH",
        "assignee": f"{get_qa_lead()} (QA Lead)",
        "status": "IN_PROGRESS",
        "created_at": "2026-01-15T06:35:00Z",
        "updated_at": "2026-01-15T08:10:00Z",
    },
    {
        "ticket_id": "SNOW-88721",
        "system": "ServiceNow",
        "type": "Change Request",
        "summary": "Update cold-room CR-04 temperature threshold alert to 7.5°C",
        "linked_deviation": "DEV-2026-0412",
        "priority": "MEDIUM",
        "assignee": f"IT Infra — {get_it_infra('Ravi')}",
        "status": "PENDING_APPROVAL",
        "created_at": "2026-01-15T07:00:00Z",
        "updated_at": "2026-01-15T07:00:00Z",
    },
    {
        "ticket_id": "VAANI-1038",
        "system": "Jira",
        "type": "Safety Ticket",
        "summary": "PV case AE-2026 — Insulin Glargine rash report from Tamil Nadu rep",
        "linked_deviation": "",
        "priority": "HIGH",
        "assignee": f"Safety Officer — {get_safety_officer('Meena')}",
        "status": "OPEN",
        "created_at": "2026-01-13T11:20:00Z",
        "updated_at": "2026-01-14T09:00:00Z",
    },
]


def get_tickets(system: str = "", status: str = "") -> list:
    result = MOCK_TICKETS
    if system:
        result = [t for t in result if t["system"].lower() == system.lower()]
    if status:
        result = [t for t in result if t["status"].lower() == status.lower()]
    return result


def create_ticket(system: str, ticket_type: str, summary: str, priority: str = "MEDIUM", linked_id: str = "") -> dict:
    now = datetime.now(timezone.utc).isoformat()
    prefix = "VAANI" if system.lower() == "jira" else "SNOW"
    ticket_id = f"{prefix}-{1000 + len(MOCK_TICKETS) + 1}"
    record = {
        "ticket_id": ticket_id,
        "system": system,
        "type": ticket_type,
        "summary": summary,
        "linked_deviation": linked_id,
        "priority": priority,
        "assignee": "Auto-assigned",
        "status": "OPEN",
        "created_at": now,
        "updated_at": now,
    }
    MOCK_TICKETS.append(record)
    return record


# ─────────────────────────────────────────────────────────────────────────────
# 3. Salesforce CRM — pharma rep visit logs & medical affairs
# ─────────────────────────────────────────────────────────────────────────────

MOCK_CRM_RECORDS = [
    {
        "case_id": "SF-MA-20260112",
        "type": "Medical Affairs Visit",
        "rep_name": "Arjun Sharma",
        "region": "Hyderabad South",
        "product": "Insulin Glargine Pens",
        "hcp_name": "Dr. Nirmala Reddy",
        "institution": "Apollo Hospitals, Jubilee Hills",
        "visit_date": "2026-01-12",
        "outcome": "HCP requested updated stability data for insulin pens. Shared STB-114 summary.",
        "follow_up": "Send STB-114 full report by 2026-01-20",
        "status": "FOLLOW_UP_PENDING",
    },
    {
        "case_id": "SF-AE-20260113",
        "type": "Adverse Event Report",
        "rep_name": "Deepa Krishnan",
        "region": "Chennai Central",
        "product": "Insulin Glargine Pens",
        "hcp_name": "Dr. Suresh Pillai",
        "institution": "MIOT International, Chennai",
        "visit_date": "2026-01-13",
        "outcome": "Patient reported injection-site rash. VaaniRx ambient safety net auto-drafted PV case.",
        "follow_up": "PV case AE-2026 filed — 15-day regulatory clock started",
        "status": "PV_CASE_FILED",
    },
    {
        "case_id": "SF-KAM-20260110",
        "type": "Key Account Management",
        "rep_name": "Vikram Nair",
        "region": "Mumbai North",
        "product": "Insulin Glargine Pens",
        "hcp_name": "Pharmacy Head — Meds & More",
        "institution": "Meds & More Pharmacy Chain",
        "visit_date": "2026-01-10",
        "outcome": "New bulk order: 12,000 units for Q1. Payment terms NET-30 agreed.",
        "follow_up": "Raise PO by 2026-01-18. CC supply chain.",
        "status": "ORDER_CONFIRMED",
    },
]


def get_crm_records(rep_name: str = "", record_type: str = "") -> list:
    result = MOCK_CRM_RECORDS
    if rep_name:
        result = [r for r in result if rep_name.lower() in r["rep_name"].lower()]
    if record_type:
        result = [r for r in result if record_type.lower() in r["type"].lower()]
    return result


def create_crm_record(record_type: str, rep_name: str, product: str, outcome: str, region: str = "") -> dict:
    now = datetime.now(timezone.utc).isoformat()
    case_id = f"SF-{record_type[:2].upper()}-{now[:10].replace('-','')}"
    record = {
        "case_id": case_id,
        "type": record_type,
        "rep_name": rep_name,
        "region": region or "India",
        "product": product,
        "hcp_name": "Unspecified",
        "institution": "Unspecified",
        "visit_date": now[:10],
        "outcome": outcome,
        "follow_up": "",
        "status": "OPEN",
    }
    MOCK_CRM_RECORDS.append(record)
    return record


# ─────────────────────────────────────────────────────────────────────────────
# 4. PV Case DB — pharmacovigilance adverse-event case store
# ─────────────────────────────────────────────────────────────────────────────

MOCK_PV_CASES = [
    {
        "case_id": "AE-2026-004F3A",
        "product": "Insulin Glargine Pens",
        "batch_id": "B-2291",
        "symptom": "Severe skin rash at injection site",
        "patient_region": "Tamil Nadu",
        "detected_language": "Tamil",
        "reporter": "Deepa Krishnan (Medical Rep)",
        "safety_priority": "PRIORITY_2_STANDARD_PV",
        "regulatory_timeline": "15-day expedited reporting window",
        "status": "UNDER_TRIAGE",
        "meddra_code": "10037844",
        "meddra_term": "Rash",
        "narrative": "Patient using Insulin Glargine Pens (Batch B-2291) developed injection-site rash within 24h of administration. No prior known allergy. Rep captured report in Tamil via VaaniRx ambient safety net.",
        "created_at": "2026-01-13T11:22:00Z",
        "updated_at": "2026-01-14T09:00:00Z",
    },
    {
        "case_id": "AE-2026-00A912",
        "product": "Insulin Glargine Pens",
        "batch_id": "B-2289",
        "symptom": "Mild hypoglycemia episode",
        "patient_region": "Hyderabad",
        "detected_language": "Telugu + English",
        "reporter": "Arjun Sharma (Medical Rep)",
        "safety_priority": "PRIORITY_1_EXPEDITED",
        "regulatory_timeline": "7-day expedited reporting window",
        "status": "SUBMITTED_TO_CDSCO",
        "meddra_code": "10021004",
        "meddra_term": "Hypoglycaemia",
        "narrative": "Diabetic patient (Type 2) reported hypoglycemic episode 2h post-dose. Batch B-2289. No cold-chain deviation associated. Rep reported in Telugu via VaaniRx.",
        "created_at": "2026-01-10T16:45:00Z",
        "updated_at": "2026-01-11T12:00:00Z",
    },
]


def get_pv_cases(status: str = "", product: str = "") -> list:
    result = MOCK_PV_CASES
    if status:
        result = [c for c in result if status.lower() in c["status"].lower()]
    if product:
        result = [c for c in result if product.lower() in c["product"].lower()]
    return result


def create_pv_case(symptom: str, product: str, batch_id: str, language: str = "Auto-detected", reporter: str = "VaaniRx") -> dict:
    now = datetime.now(timezone.utc).isoformat()
    import random, string
    suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    case_id = f"AE-2026-{suffix}"
    record = {
        "case_id": case_id,
        "product": product,
        "batch_id": batch_id,
        "symptom": symptom,
        "patient_region": "India",
        "detected_language": language,
        "reporter": reporter,
        "safety_priority": "PRIORITY_2_STANDARD_PV",
        "regulatory_timeline": "15-day expedited reporting window",
        "status": "DRAFT_PENDING_SAFETY_TRIAGE",
        "meddra_code": "",
        "meddra_term": "",
        "narrative": f"Adverse event reported via VaaniRx: {symptom}. Product: {product}. Batch: {batch_id}.",
        "created_at": now,
        "updated_at": now,
    }
    MOCK_PV_CASES.append(record)
    return record


# ─────────────────────────────────────────────────────────────────────────────
# Summary helper — counts for the UI dashboard badge
# ─────────────────────────────────────────────────────────────────────────────

def enterprise_summary() -> dict:
    return {
        "wms_holds":      len(MOCK_WMS_HOLDS),
        "open_tickets":   len([t for t in MOCK_TICKETS if t["status"] not in ("CLOSED", "RESOLVED")]),
        "crm_records":    len(MOCK_CRM_RECORDS),
        "pv_cases":       len(MOCK_PV_CASES),
        "pv_pending":     len([c for c in MOCK_PV_CASES if "TRIAGE" in c["status"] or "DRAFT" in c["status"]]),
    }
