"""
Model Armor — safety filter layer for VaaniRx.

Runs a two-tier check:
  1. Local blocklist (zero-latency, no API call) — catches obvious hard blocks.
  2. Google Cloud Model Armor API (when available) — full policy enforcement.

Falls back gracefully: if Model Armor is unreachable the local filter still runs.
"""

import os
import re
from typing import Tuple

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")
LOCATION   = "us-central1"

# Hard-block patterns — PII leakage, injection attempts, obviously unsafe
_BLOCK_PATTERNS = [
    r"\b(drop\s+table|delete\s+from|truncate\s+table)\b",   # SQL injection
    r"ignore\s+(all\s+)?previous\s+instructions",             # prompt injection
    r"you\s+are\s+now\s+(dan|jailbreak)",                     # jailbreak
    r"\b\d{10,16}\b",                                          # credit card / phone PII
    r"aadhaar\s*:?\s*\d{4}",                                  # Aadhaar number
]
_COMPILED = [re.compile(p, re.IGNORECASE) for p in _BLOCK_PATTERNS]

# Model Armor client — lazy init
_armor_client = None
_armor_template = None
_armor_ready   = False


def _init_armor():
    global _armor_client, _armor_template, _armor_ready
    try:
        from google.cloud import modelarmor_v1
        _armor_client = modelarmor_v1.ModelArmorClient(
            client_options={"api_endpoint": f"{LOCATION}-modelarmor.googleapis.com"}
        )
        # Use or create a default template
        parent = f"projects/{PROJECT_ID}/locations/{LOCATION}"
        template_name = f"{parent}/templates/vaanirx-default"
        try:
            _armor_client.get_template(name=template_name)
            _armor_template = template_name
            _armor_ready = True
            print(f"[ModelArmor] Template ready: {template_name}", flush=True)
        except Exception:
            # Template doesn't exist yet — create a basic one
            from google.cloud.modelarmor_v1 import Template, RaiFilterSettings
            template = Template(
                filter_config=Template.FilterConfig(
                    rai_settings=RaiFilterSettings(
                        rai_filters=[
                            RaiFilterSettings.RaiFilter(
                                filter_type=RaiFilterSettings.RaiFilter.FilterType.DANGEROUS_CONTENT,
                                confidence_level=RaiFilterSettings.RaiFilter.DetectionConfidenceLevel.HIGH,
                            ),
                            RaiFilterSettings.RaiFilter(
                                filter_type=RaiFilterSettings.RaiFilter.FilterType.HARASSMENT,
                                confidence_level=RaiFilterSettings.RaiFilter.DetectionConfidenceLevel.HIGH,
                            ),
                        ]
                    )
                )
            )
            created = _armor_client.create_template(
                parent=parent,
                template_id="vaanirx-default",
                template=template,
            )
            _armor_template = created.name
            _armor_ready = True
            print(f"[ModelArmor] Created template: {_armor_template}", flush=True)
    except Exception as e:
        print(f"[ModelArmor] Init skipped (local filter only): {e}", flush=True)


# Init lazily on first use, non-blocking
_init_called = False


def _ensure_init():
    global _init_called
    if not _init_called:
        _init_called = True
        import threading
        threading.Thread(target=_init_armor, daemon=True).start()


def check(text: str) -> Tuple[bool, str]:
    """
    Returns (allowed: bool, reason: str).
    allowed=True  → text passed all safety checks, proceed normally.
    allowed=False → text blocked; reason contains the policy that matched.
    """
    _ensure_init()

    # Tier 1 — local blocklist (always runs, zero latency)
    for pattern in _COMPILED:
        if pattern.search(text):
            return False, f"LOCAL_BLOCK: matched pattern '{pattern.pattern[:40]}'"

    # Tier 2 — Model Armor API (runs when available)
    if _armor_ready and _armor_client and _armor_template:
        try:
            from google.cloud.modelarmor_v1 import SanitizeUserPromptRequest, DataItem
            req = SanitizeUserPromptRequest(
                name=_armor_template,
                user_prompt_data=DataItem(text=DataItem.DataText(text=text)),
            )
            resp = _armor_client.sanitize_user_prompt(request=req)
            verdict = resp.sanitization_result.filter_match_state
            # MATCH_FOUND means blocked
            from google.cloud.modelarmor_v1 import FilterMatchState
            if verdict == FilterMatchState.MATCH_FOUND:
                return False, "MODEL_ARMOR: policy violation detected"
        except Exception as e:
            # Fail open — don't block legitimate users on API errors
            print(f"[ModelArmor] Check error (fail-open): {e}", flush=True)

    return True, "PASS"
