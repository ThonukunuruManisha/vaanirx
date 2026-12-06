"""
Vertex AI Agent Engine — deploy VaaniRxAgent to managed cloud runtime.

Provides:
  deploy()   — package and deploy the ADK agent to Vertex AI Agent Engine
  undeploy() — remove the deployment
  query()    — send a one-shot query to the deployed agent (REST)

Usage:
  python -m backend.agent_engine deploy
  python -m backend.agent_engine query "What is the SOP for cold chain excursion?"
"""

import os
import sys
from typing import Optional

PROJECT_ID   = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")
LOCATION     = "us-central1"
STAGING_BUCKET = os.getenv("AGENT_ENGINE_BUCKET", f"gs://{PROJECT_ID}-vaanirx-agent")
AGENT_ENGINE_ID = os.getenv("AGENT_ENGINE_ID", "")


def deploy(display_name: str = "VaaniRxAgent") -> str:
    """
    Deploy the ADK agent to Vertex AI Agent Engine.
    Returns the Agent Engine resource ID.

    Prerequisites:
      - GOOGLE_CLOUD_PROJECT env var set
      - AGENT_ENGINE_BUCKET GCS bucket created
      - ADC credentials with roles/aiplatform.user
    """
    try:
        import vertexai
        from vertexai.preview import reasoning_engines
        from .adk_agent import root_agent

        if root_agent is None:
            raise RuntimeError("root_agent failed to build — check adk_agent.py")

        vertexai.init(project=PROJECT_ID, location=LOCATION, staging_bucket=STAGING_BUCKET)

        engine = reasoning_engines.AdkApp(agent=root_agent, enable_tracing=True)
        deployed = reasoning_engines.ReasoningEngine.create(
            engine,
            requirements=[
                "google-adk>=2.0.0",
                "google-cloud-firestore>=2.19.0",
                "google-cloud-bigquery>=3.0.0",
            ],
            display_name=display_name,
            description="VaaniRx GxP pharma cold-chain voice agent (Vertex AI Agent Engine)",
        )
        engine_id = deployed.resource_name
        print(f"[AgentEngine] Deployed: {engine_id}", flush=True)
        print(f"[AgentEngine] Set AGENT_ENGINE_ID={engine_id} in your .env to query it.", flush=True)
        return engine_id

    except Exception as e:
        print(f"[AgentEngine] Deploy error: {e}", flush=True)
        return ""


def query(user_input: str, session_id: str = "demo") -> str:
    """
    Send a query to the deployed Vertex AI Agent Engine instance.
    Requires AGENT_ENGINE_ID env var set from a prior deploy() call.
    """
    if not AGENT_ENGINE_ID:
        return "[AgentEngine] AGENT_ENGINE_ID not set. Run deploy() first."
    try:
        import vertexai
        from vertexai.preview import reasoning_engines
        vertexai.init(project=PROJECT_ID, location=LOCATION)

        engine = reasoning_engines.ReasoningEngine(AGENT_ENGINE_ID)
        response = engine.query(input=user_input, session_id=session_id)
        return str(response)
    except Exception as e:
        return f"[AgentEngine] Query error: {e}"


def undeploy() -> bool:
    """Remove the deployed Agent Engine instance."""
    if not AGENT_ENGINE_ID:
        print("[AgentEngine] AGENT_ENGINE_ID not set.", flush=True)
        return False
    try:
        import vertexai
        from vertexai.preview import reasoning_engines
        vertexai.init(project=PROJECT_ID, location=LOCATION)
        engine = reasoning_engines.ReasoningEngine(AGENT_ENGINE_ID)
        engine.delete()
        print(f"[AgentEngine] Deleted: {AGENT_ENGINE_ID}", flush=True)
        return True
    except Exception as e:
        print(f"[AgentEngine] Undeploy error: {e}", flush=True)
        return False


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"
    if cmd == "deploy":
        deploy()
    elif cmd == "query":
        q = " ".join(sys.argv[2:]) or "What is the SOP for cold chain excursion?"
        print(query(q))
    elif cmd == "undeploy":
        undeploy()
    else:
        print("Usage: python -m backend.agent_engine [deploy|query <text>|undeploy]")
