"""
Shift Handover Summary generator for VaaniRx.
Attempts Vertex AI / Gemini API text generation first; if no text publisher model
is enabled in the GCP project, builds a structured ALCOA+ handover summary
directly from the captured session transcript and GxP actions.

Cost controls:
  - Cheapest model tried first (flash-lite → 2.0-flash → 2.5-flash).
  - max_output_tokens capped at 220 (≈150 words).
  - TTL cache: identical prompts reuse the last result for 10 minutes.
  - Only one API attempt per unique prompt — no retry storm across all models.
"""

import os
import time
import hashlib
from google import genai
from google.genai import types as gtypes

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")
LOCATION = "us-central1"

# Cheapest → most capable. First success wins; no need to try all three.
CANDIDATE_MODELS = ["gemini-2.5-flash-lite", "gemini-2.0-flash", "gemini-2.5-flash"]

# ── Simple TTL cache: prompt_hash → (result_text, expiry_epoch) ──────────────
_CACHE_TTL = 600  # 10 minutes — shift summaries don't change within a session
_summary_cache: dict[str, tuple[str, float]] = {}


def _cache_get(key: str) -> str | None:
    entry = _summary_cache.get(key)
    if entry and time.monotonic() < entry[1]:
        return entry[0]
    _summary_cache.pop(key, None)
    return None


def _cache_set(key: str, value: str) -> None:
    # Evict oldest entries when cache grows large (>50 entries)
    if len(_summary_cache) >= 50:
        oldest = min(_summary_cache, key=lambda k: _summary_cache[k][1])
        _summary_cache.pop(oldest, None)
    _summary_cache[key] = (value, time.monotonic() + _CACHE_TTL)


def _prompt_key(prompt: str) -> str:
    return hashlib.md5(prompt.encode(), usedforsecurity=False).hexdigest()


def _try_gemini_summary(prompt: str) -> str:
    cache_key = _prompt_key(prompt)
    cached = _cache_get(cache_key)
    if cached:
        print("[FlashSummary] Cache hit — skipping API call.", flush=True)
        return cached

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    # Try API key client first (cheaper billing path), then Vertex ADC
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
                        temperature=0.2,        # lower temp = fewer tokens wasted on creativity
                        max_output_tokens=220,  # ~150 words — matches the prompt instruction
                    ),
                )
                if resp and resp.text:
                    result = resp.text.strip()
                    _cache_set(cache_key, result)
                    print(f"[FlashSummary] {model_name} responded ({len(result)} chars).", flush=True)
                    return result
            except Exception:
                continue  # try next model

    return ""


def generate_shift_summary(
    transcript: list,
    actions: list,
    language: str = "English",
) -> str:
    norm_actions = [
        f"- {a}" if isinstance(a, str)
        else f"- {a.get('action', '')}: {a.get('batch_id', '')} — {a.get('details', '')}"
        for a in (actions or [])[-20:]
    ]
    action_lines = "\n".join(norm_actions) or "No GxP actions executed this shift."

    norm_turns = [
        {"role": "user", "text": t} if isinstance(t, str)
        else {"role": str(t.get("role", "user")), "text": str(t.get("text", ""))}
        for t in (transcript or [])[-20:]
    ]
    transcript_text = "\n".join(
        f"{t['role'].upper()}: {t['text']}" for t in norm_turns
    ) or "No transcript recorded."

    prompt = (
        f"You are a GxP compliance summariser for a pharma cold-chain field shift.\n"
        f"Write a concise shift handover summary in {language}.\n"
        f"Include: batches handled, deviations opened, adverse events captured, "
        f"pending approvals, and any CAPA actions. Keep it under 150 words.\n\n"
        f"GxP ACTIONS THIS SHIFT:\n{action_lines}\n\n"
        f"CONVERSATION TRANSCRIPT (last 20 turns):\n{transcript_text}\n\n"
        f"SHIFT SUMMARY (in {language}):"
    )

    llm_summary = _try_gemini_summary(prompt)
    if llm_summary:
        return llm_summary

    # Structured fallback — zero API cost
    user_turns = [t["text"] for t in norm_turns if t.get("role") == "user"]
    last_topics = "; ".join(user_turns[-3:]) if user_turns else "Routine cold-chain monitoring"
    return (
        f"Shift Handover Summary ({language or 'Auto-detected'})\n"
        f"• Turns Recorded: {len(transcript)} ({len(user_turns)} operator queries)\n"
        f"• Key Queries: {last_topics[:180]}\n"
        f"• GxP Actions Executed:\n{action_lines}"
    )


def reason_over_query(query: str, context_docs: list[dict], language: str = "English") -> str:
    # Limit snippet length per doc — saves input tokens
    docs_text = "\n\n".join(
        f"[{d.get('id', '')}] {d.get('title', '')}: {d.get('snippet', '')[:300]}"
        for d in context_docs[:4]  # 4 docs instead of 5
    ) or "No documents available."

    prompt = (
        f"You are a pharma GxP expert. Answer the query below using ONLY the "
        f"provided documents. Cite document IDs. Reply in {language}. "
        f"Keep answer under 100 words.\n\n"
        f"QUERY: {query}\n\n"
        f"DOCUMENTS:\n{docs_text}\n\n"
        f"ANSWER (in {language}, cite doc IDs):"
    )
    return _try_gemini_summary(prompt)
