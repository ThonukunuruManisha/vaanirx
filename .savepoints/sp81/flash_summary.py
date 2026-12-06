"""
Shift Handover Summary generator for VaaniRx.
Attempts Vertex AI / Gemini API text generation first; if no text publisher model
is enabled in the GCP project, builds a structured ALCOA+ handover summary
directly from the captured session transcript and GxP actions.
"""

import os
from google import genai
from google.genai import types as gtypes

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")
LOCATION = "us-central1"
CANDIDATE_MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-flash-lite"]


def _try_gemini_summary(prompt: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    clients = []
    if api_key:
        clients.append(genai.Client(api_key=api_key))
    clients.append(genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION))

    for client in clients:
        for model_name in CANDIDATE_MODELS:
            try:
                resp = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=gtypes.GenerateContentConfig(
                        temperature=0.3,
                        max_output_tokens=300,
                    ),
                )
                if resp and resp.text:
                    return resp.text.strip()
            except Exception:
                continue
    return ""


def generate_shift_summary(
    transcript: list[dict],
    actions: list[dict],
    language: str = "English",
) -> str:
    action_lines = "\n".join(
        f"- {a.get('action', '')}: {a.get('batch_id', '')} — {a.get('details', '')}"
        for a in actions[-20:]
    ) or "No GxP actions executed this shift."

    transcript_text = "\n".join(
        f"{t['role'].upper()}: {t['text']}" for t in transcript[-30:]
    ) or "No transcript recorded."

    prompt = (
        f"You are a GxP compliance summariser for a pharma cold-chain field shift.\n"
        f"Write a concise shift handover summary in {language}.\n"
        f"Include: batches handled, deviations opened, adverse events captured, "
        f"pending approvals, and any CAPA actions. Keep it under 150 words.\n\n"
        f"GxP ACTIONS THIS SHIFT:\n{action_lines}\n\n"
        f"CONVERSATION TRANSCRIPT (last 30 turns):\n{transcript_text}\n\n"
        f"SHIFT SUMMARY (in {language}):"
    )

    llm_summary = _try_gemini_summary(prompt)
    if llm_summary:
        return llm_summary

    user_turns = [t["text"] for t in transcript if t.get("role") == "user"]
    last_topics = "; ".join(user_turns[-3:]) if user_turns else "Routine cold-chain monitoring"
    return (
        f"Shift Handover Summary ({language or 'Auto-detected'})\n"
        f"• Turns Recorded: {len(transcript)} ({len(user_turns)} operator queries)\n"
        f"• Key Queries: {last_topics[:180]}\n"
        f"• GxP Actions Executed:\n{action_lines}"
    )


def reason_over_query(query: str, context_docs: list[dict], language: str = "English") -> str:
    docs_text = "\n\n".join(
        f"[{d.get('id', '')}] {d.get('title', '')}: {d.get('snippet', '')[:400]}"
        for d in context_docs[:5]
    ) or "No documents available."

    prompt = (
        f"You are a pharma GxP expert. Answer the query below using ONLY the "
        f"provided documents. Cite document IDs. Reply in {language}.\n\n"
        f"QUERY: {query}\n\n"
        f"DOCUMENTS:\n{docs_text}\n\n"
        f"ANSWER (in {language}, cite doc IDs):"
    )
    return _try_gemini_summary(prompt)
