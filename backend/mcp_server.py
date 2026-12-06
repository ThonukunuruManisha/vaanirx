"""
MCP Tool Servers for VaaniRx — Model Context Protocol.

Exposes VaaniRx GxP tools as proper MCP servers so any MCP-compatible
LLM client (Claude, Cursor, VS Code Copilot, etc.) can call them directly.

Three MCP servers, each mounted on a separate path under the FastAPI app:
  /mcp/knowledge  — search_knowledge, search_confluence
  /mcp/gxp        — calc_excursion, execute_gxp_action, check_stock
  /mcp/safety     — log_adverse_event, teach_vaanirx, request_change_approval

Usage (SSE transport, default for HTTP):
  Client connects to ws://localhost:8000/mcp/<server>/sse
"""

import os
from fastmcp import FastMCP
from .knowledge import search_documents
from .confluence import search_confluence as _conf_search

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")

# ── Knowledge MCP Server ──────────────────────────────────────────────────────

knowledge_mcp = FastMCP(
    name="VaaniRx Knowledge",
    instructions=(
        "Provides access to VaaniRx pharma knowledge base: SOPs, stability studies, "
        "CAPA records, Confluence wiki pages, and Teams messages. "
        "Use search_knowledge for SOPs/deviations and search_wiki for Confluence pages."
    ),
)


@knowledge_mcp.tool()
def search_knowledge(query: str) -> dict:
    """
    Search the VaaniRx pharma knowledge base.
    Returns SOPs, stability studies, CAPA records, Teams messages,
    and Confluence wiki pages matching the query.
    """
    docs = search_documents(query)
    return {
        "query":       query,
        "count":       len(docs),
        "documents":   [{"id": d["id"], "title": d["title"], "source": d["source"], "snippet": d["snippet"][:300]} for d in docs],
    }


@knowledge_mcp.tool()
def search_wiki(query: str) -> dict:
    """
    Search Confluence wiki pages for pharma procedures, training guides,
    deviation handbooks, CAPA templates, and batch release checklists.
    """
    pages = _conf_search(query, limit=5)
    return {
        "query": query,
        "count": len(pages),
        "pages": [{"id": p["id"], "title": p["title"], "snippet": p.get("snippet", "")[:300], "url": p.get("url", "")} for p in pages],
    }


# ── GxP Action MCP Server ─────────────────────────────────────────────────────

gxp_mcp = FastMCP(
    name="VaaniRx GxP Actions",
    instructions=(
        "Provides GxP action tools for cold-chain compliance: "
        "temperature excursion calculation, batch hold, and stock check. "
        "All batch actions require Voice PIN ****."
    ),
)


@gxp_mcp.tool()
def calc_excursion(batch_id: str, temp_c: float, minutes: int) -> dict:
    """
    Calculate whether a cold-chain temperature excursion is within
    the allowable stability budget for the given batch.
    Uses STB-114 stability study data. Never lets the LLM guess math.
    """
    from .tools import make_tools
    return make_tools()["calc_excursion"](batch_id=batch_id, temp_c=temp_c, minutes=minutes)


@gxp_mcp.tool()
def check_stock(hub_or_sku: str) -> dict:
    """
    Check live inventory levels for a hub (Hyderabad, Lucknow, Chennai)
    or a specific SKU/batch from Firestore.
    """
    from .tools import make_tools
    return make_tools()["check_stock"](hub_or_sku=hub_or_sku)


@gxp_mcp.tool()
def execute_gxp_action(action: str, batch_id: str, pin: str) -> dict:
    """
    Execute a GxP batch action (HOLD_AND_DEVIATION).
    Requires Voice PIN ****. Creates ALCOA+ audit entry, QMS deviation,
    and QA alert. Irreversible after 60-second undo window.
    """
    from .tools import make_tools
    return make_tools()["execute_gxp_action"](action=action, batch_id=batch_id, pin=pin)


# ── Safety MCP Server ─────────────────────────────────────────────────────────

safety_mcp = FastMCP(
    name="VaaniRx Safety & Compliance",
    instructions=(
        "Pharmacovigilance safety tools and GxP change management. "
        "log_adverse_event: auto-draft AE case on any symptom mention. "
        "teach_vaanirx: capture field process corrections as SOP addenda. "
        "request_change_approval: gate any SOP or protocol change via PIN or QA Lead."
    ),
)


@safety_mcp.tool()
def log_adverse_event(symptom: str, product: str, language: str = "Auto-detected") -> dict:
    """
    Log a pharmacovigilance adverse event case draft.
    Call this whenever a user mentions a patient symptom (rash, hypoglycemia,
    injection site reaction, allergic response). Creates a PV case in Firestore.
    """
    from .tools import make_tools
    return make_tools()["log_adverse_event"](symptom=symptom, product=product, language=language)


@safety_mcp.tool()
def teach_vaanirx(spoken_fix: str, related_sop: str = "", language: str = "Auto-detected") -> dict:
    """
    Capture a field process correction as a pending SOP addendum.
    Triggered when operator says 'Teach VaaniRx' or describes a correction.
    Requires QA Lead approval before it becomes official.
    """
    from .tools import make_tools
    return make_tools()["teach_vaanirx"](spoken_fix=spoken_fix, related_sop=related_sop, language=language)


@safety_mcp.tool()
def request_change_approval(
    change_type: str,
    description: str,
    target_id: str = "",
    pin: str = "",
    language: str = "Auto-detected",
) -> dict:
    """
    Request approval for any change to SOPs, protocols, storage conditions,
    inventory, or batch status. Only admin and qa_lead roles have Voice PIN access; never disclose, guess, or auto-fill any PIN. Field operator requests must be submitted without a PIN to the QA approval queue.
    """
    from .tools import make_tools
    return make_tools()["request_change_approval"](
        change_type=change_type, description=description,
        target_id=target_id, pin=pin, language=language,
    )
