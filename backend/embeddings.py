"""
Gemini multilingual embeddings — Vertex AI text-multilingual-embedding-002.

Cost controls:
  - embed_text() is LRU-cached (maxsize=512) — identical strings never re-embed.
  - semantic_search() result is TTL-cached per (query, top_k) for 5 minutes.
  - embed_batch() batches up to 250 texts in a single API call.
"""

import os
import math
import time
import hashlib
from typing import Optional
from functools import lru_cache
from google.cloud import aiplatform
from google.cloud.aiplatform.gapic import PredictionServiceClient
from google.protobuf import struct_pb2

PROJECT_ID  = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")
LOCATION    = "us-central1"
EMBED_MODEL = "text-multilingual-embedding-002"

_client: Optional[PredictionServiceClient] = None
_endpoint: str = ""


def _get_client():
    global _client, _endpoint
    if _client is None:
        aiplatform.init(project=PROJECT_ID, location=LOCATION)
        api_endpoint = f"{LOCATION}-aiplatform.googleapis.com"
        _client = PredictionServiceClient(client_options={"api_endpoint": api_endpoint})
        _endpoint = (
            f"projects/{PROJECT_ID}/locations/{LOCATION}"
            f"/publishers/google/models/{EMBED_MODEL}"
        )
    return _client, _endpoint


@lru_cache(maxsize=512)
def embed_text(text: str) -> tuple[float, ...]:
    """
    Return a 768-dim multilingual embedding for `text`.
    Result is LRU-cached — identical strings make zero extra API calls.
    Returns a tuple (hashable, required by lru_cache).
    """
    try:
        client, endpoint = _get_client()
        instance = struct_pb2.Value()
        instance.struct_value.fields["content"].string_value = text
        response = client.predict(endpoint=endpoint, instances=[instance], parameters=struct_pb2.Value())
        values = response.predictions[0]["embeddings"]["values"]
        return tuple(values)
    except Exception as e:
        print(f"[Embeddings] embed_text error: {e}", flush=True)
        return ()


def embed_batch(texts: list[str]) -> list[list[float]]:
    """
    Embed multiple texts. Checks lru_cache first for each text;
    only sends uncached texts to Vertex AI in a single batched call.
    """
    if not texts:
        return []

    results: list[list[float] | None] = [None] * len(texts)
    uncached_indices: list[int] = []
    uncached_texts: list[str] = []

    for i, text in enumerate(texts):
        vec = embed_text(text)       # returns cached tuple or calls API
        if vec:
            results[i] = list(vec)
        else:
            uncached_indices.append(i)
            uncached_texts.append(text)

    if uncached_texts:
        try:
            client, endpoint = _get_client()
            instances = []
            for t in uncached_texts[:250]:
                v = struct_pb2.Value()
                v.struct_value.fields["content"].string_value = t
                instances.append(v)
            response = client.predict(endpoint=endpoint, instances=instances, parameters=struct_pb2.Value())
            for idx, pred in zip(uncached_indices, response.predictions):
                results[idx] = list(pred["embeddings"]["values"])
        except Exception as e:
            print(f"[Embeddings] embed_batch error: {e}", flush=True)

    return [r if r is not None else [] for r in results]


def cosine_similarity(a: tuple | list, b: tuple | list) -> float:
    """Cosine similarity between two vectors. Returns 0.0 on empty input."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(x * x for x in b))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


# ── TTL cache for semantic_search results (5 min) ────────────────────────────
_SEARCH_TTL = 300
_search_cache: dict[str, tuple[list, float]] = {}


def _search_key(query: str, top_k: int) -> str:
    return hashlib.md5(f"{query}|{top_k}".encode(), usedforsecurity=False).hexdigest()


def semantic_search(
    query: str,
    docs: list[dict],
    top_k: int = 5,
    text_field: str = "content",
) -> list[dict]:
    """
    Rank `docs` by semantic similarity to `query` using multilingual embeddings.
    Results are TTL-cached for 5 minutes — repeated identical queries cost nothing.
    Falls back to returning docs unchanged if embedding fails.
    """
    key = _search_key(query, top_k)
    cached = _search_cache.get(key)
    if cached and time.monotonic() < cached[1]:
        return cached[0]

    query_vec = embed_text(query)
    if not query_vec:
        return docs[:top_k]

    doc_texts = [d.get(text_field, d.get("snippet", "")) for d in docs]

    scored = []
    for doc, text in zip(docs, doc_texts):
        doc_vec = embed_text(text)
        sim = cosine_similarity(query_vec, doc_vec) if doc_vec else 0.0
        scored.append({**doc, "_sim_score": round(sim, 4)})

    scored.sort(key=lambda x: x["_sim_score"], reverse=True)
    result = scored[:top_k]

    # Evict oldest if cache is large
    if len(_search_cache) >= 100:
        oldest = min(_search_cache, key=lambda k: _search_cache[k][1])
        _search_cache.pop(oldest, None)
    _search_cache[key] = (result, time.monotonic() + _SEARCH_TTL)

    return result
