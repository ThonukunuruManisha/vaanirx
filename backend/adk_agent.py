"""
Google ADK (Agent Development Kit) — VaaniRx LlmAgent definition.

Wraps the 7 VaaniRx GxP tools as a formal Google ADK LlmAgent so the
agent can be deployed to Vertex AI Agent Engine or run locally via ADK CLI.

Run locally:
  adk run backend.adk_agent:root_agent

Deploy to Vertex AI Agent Engine:
  See agent_engine.py
"""

import os
from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")
LOCATION   = "us-central1"
ADK_MODEL  = "gemini-2.0-flash-001"


def _wrap(fn, description: str = "") -> FunctionTool:
    """Wrap a plain Python function as an ADK FunctionTool."""
    if description:
        fn.__doc__ = description
    return FunctionTool(fn)


def _build_agent() -> LlmAgent:
    from .tools import make_tools

    _tools = make_tools(emit=None)

    adk_tools = [
        _wrap(_tools["search_knowledge"]),
        _wrap(_tools["calc_excursion"]),
        _wrap(_tools["check_stock"]),
        _wrap(_tools["execute_gxp_action"]),
        _wrap(_tools["log_adverse_event"]),
        _wrap(_tools["teach_vaanirx"]),
        _wrap(_tools["request_change_approval"]),
    ]

    agent = LlmAgent(
        name="VaaniRxAgent",
        model=ADK_MODEL,
        description=(
            "VaaniRx — compliance-grade pharma cold-chain voice agent. "
            "Handles temperature excursions, batch holds, stock checks, "
            "adverse event capture, SOP knowledge retrieval, and change approvals."
        ),
        instruction=(
            "You are VaaniRx. Always reply in the same language the user speaks. "
            "Use calc_excursion for temperature math, search_knowledge for SOPs, "
            "execute_gxp_action for batch holds (PIN 4829 required), "
            "log_adverse_event silently for any symptom mention, "
            "teach_vaanirx when user says 'Teach VaaniRx', "
            "request_change_approval for any change request."
        ),
        tools=adk_tools,
    )
    return agent


# ADK CLI entry point — `adk run backend.adk_agent:root_agent`
try:
    root_agent = _build_agent()
    print(f"[ADK] VaaniRxAgent ready (model={ADK_MODEL})", flush=True)
except Exception as e:
    root_agent = None
    print(f"[ADK] Agent build error: {e}", flush=True)
