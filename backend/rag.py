"""
Vertex AI RAG Engine integration for VaaniRx.

Two-tier retrieval:
  1. Vertex AI RAG corpus (when VERTEX_RAG_CORPUS env var is set) — cloud semantic search.
  2. Local embedding-based semantic search (fallback) — uses embeddings.py.

Both return the same doc schema as KNOWLEDGE_DOCS so they're drop-in replacements
for the keyword search in knowledge.py.

Cost controls:
  - rag_search() results are TTL-cached for 5 minutes per (query, top_k).
  - Identical knowledge-base queries within a session cost zero embedding calls.
"""

import os
import time
import hashlib
from typing import Optional
from google.cloud import aiplatform

PROJECT_ID   = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")
LOCATION     = "us-central1"
RAG_CORPUS   = os.getenv("VERTEX_RAG_CORPUS", "")   # e.g. "projects/.../ragCorpora/..."

_rag_ready = False
_rag_retrieval = None


def _init_rag():
    global _rag_ready, _rag_retrieval
    if not RAG_CORPUS:
        print("[RAG] VERTEX_RAG_CORPUS not set — using local embedding fallback.", flush=True)
        return
    try:
        from vertexai.preview import rag
        _rag_retrieval = rag.Retrieval(
            source=rag.VertexRagStore(rag_corpora=[RAG_CORPUS], similarity_top_k=5)
        )
        _rag_ready = True
        print(f"[RAG] Vertex AI RAG corpus connected: {RAG_CORPUS}", flush=True)
    except Exception as e:
        print(f"[RAG] Corpus init error: {e} — using local fallback.", flush=True)


_init_rag()

# ── TTL cache for rag_search: (query_hash) → (results, expiry) ───────────────
_RAG_CACHE_TTL = 300   # 5 minutes
_rag_cache: dict[str, tuple[list, float]] = {}


def _rag_key(query: str, top_k: int) -> str:
    return hashlib.md5(f"{query.lower().strip()}|{top_k}".encode(), usedforsecurity=False).hexdigest()


def rag_search(query: str, top_k: int = 5) -> list[dict]:
    """
    Search the knowledge base using Vertex AI RAG or local embedding fallback.
    Results are TTL-cached for 5 minutes — repeated queries within a session are free.
    """
    key = _rag_key(query, top_k)
    cached = _rag_cache.get(key)
    if cached and time.monotonic() < cached[1]:
        print(f"[RAG] Cache hit for '{query[:40]}'", flush=True)
        return cached[0]

    if _rag_ready and _rag_retrieval:
        results = _search_corpus(query, top_k)
    else:
        results = _search_local_embeddings(query, top_k)

    if results:
        if len(_rag_cache) >= 200:
            oldest = min(_rag_cache, key=lambda k: _rag_cache[k][1])
            _rag_cache.pop(oldest, None)
        _rag_cache[key] = (results, time.monotonic() + _RAG_CACHE_TTL)

    return results


def _search_corpus(query: str, top_k: int) -> list[dict]:
    """Query the Vertex AI RAG corpus and map results to knowledge doc schema."""
    try:
        from vertexai.preview import rag
        import vertexai
        vertexai.init(project=PROJECT_ID, location=LOCATION)

        response = rag.retrieval_query(
            rag_resources=[rag.RagResource(rag_corpus=RAG_CORPUS)],
            text=query,
            similarity_top_k=top_k,
        )
        docs = []
        for ctx in response.contexts.contexts:
            docs.append({
                "id":           ctx.source_uri.split("/")[-1] if ctx.source_uri else "RAG-RESULT",
                "title":        ctx.source_display_name or ctx.source_uri or "RAG Document",
                "type":         "RAG Result",
                "language":     "EN",
                "source":       "Vertex AI RAG",
                "snippet":      ctx.text[:500] if ctx.text else "",
                "translations": {},
                "_sim_score":   ctx.score if hasattr(ctx, "score") else 0.0,
            })
        print(f"[RAG] Corpus search '{query[:40]}' → {len(docs)} results", flush=True)
        return docs
    except Exception as e:
        print(f"[RAG] Corpus search error: {e} — falling back to local.", flush=True)
        return _search_local_embeddings(query, top_k)


def _search_local_embeddings(query: str, top_k: int) -> list[dict]:
    """Semantic search over local KNOWLEDGE_DOCS using multilingual embeddings."""
    try:
        from .knowledge import KNOWLEDGE_DOCS
        from .embeddings import semantic_search
        results = semantic_search(query, KNOWLEDGE_DOCS, top_k=top_k, text_field="content")
        print(f"[RAG] Local embedding search '{query[:40]}' → {len(results)} results", flush=True)
        return results
    except Exception as e:
        print(f"[RAG] Local embedding search error: {e}", flush=True)
        return []


def create_rag_corpus(display_name: str = "VaaniRx Pharma Knowledge") -> str:
    """
    One-time setup: create a Vertex AI RAG corpus and return its resource name.
    Call this once from a setup script; store the result in VERTEX_RAG_CORPUS env var.
    """
    try:
        from vertexai.preview import rag
        import vertexai
        vertexai.init(project=PROJECT_ID, location=LOCATION)
        corpus = rag.create_corpus(display_name=display_name)
        print(f"[RAG] Created corpus: {corpus.name}", flush=True)
        return corpus.name
    except Exception as e:
        print(f"[RAG] create_corpus error: {e}", flush=True)
        return ""


def upload_docs_to_corpus(corpus_name: str, gcs_uris: list[str]) -> bool:
    """
    Upload GCS document URIs (PDFs, text) to the RAG corpus for indexing.
    Example: gcs_uris = ["gs://my-bucket/SOP-QA-017.pdf"]
    """
    try:
        from vertexai.preview import rag
        import vertexai
        vertexai.init(project=PROJECT_ID, location=LOCATION)
        rag.import_files(
            corpus_name=corpus_name,
            paths=gcs_uris,
            transformation_config=rag.TransformationConfig(
                chunking_config=rag.ChunkingConfig(chunk_size=512, chunk_overlap=50)
            ),
        )
        print(f"[RAG] Uploaded {len(gcs_uris)} docs to corpus.", flush=True)
        return True
    except Exception as e:
        print(f"[RAG] upload_docs error: {e}", flush=True)
        return False
