"""Pinecone-backed memory of past agent runs."""
from __future__ import annotations

import hashlib
import config

# Lazy init
_index = None


def _get_index():
    global _index
    if _index is not None:
        return _index
    if not config.PINECONE_API_KEY:
        return None
    try:
        from pinecone import Pinecone
        pc = Pinecone(api_key=config.PINECONE_API_KEY)
        _index = pc.Index(config.PINECONE_INDEX)
        return _index
    except Exception:
        return None


def _embed(text: str) -> list[float]:
    """Use OpenAI embeddings via Groq-compatible endpoint."""
    try:
        from openai import OpenAI
        client = OpenAI(api_key=config.GROQ_API_KEY, base_url=config.GROQ_BASE_URL)
        resp = client.embeddings.create(
            model="text-embedding-3-small",
            input=text[:2000],
            dimensions=1024,
        )
        return resp.data[0].embedding
    except Exception:
        return [0.0] * 1024


async def store_run(run_id: str, query: str, summary: str) -> None:
    """Store a research run in Pinecone."""
    index = _get_index()
    if not index:
        return
    try:
        vector = _embed(f"{query} {summary}")
        index.upsert(vectors=[{
            "id": run_id,
            "values": vector,
            "metadata": {"query": query[:500], "summary": summary[:500]},
        }])
    except Exception:
        pass


async def retrieve_similar_runs(query: str, top_k: int = 2) -> str:
    """Retrieve similar past runs from Pinecone."""
    index = _get_index()
    if not index:
        return ""
    try:
        vector = _embed(query)
        results = index.query(vector=vector, top_k=top_k, include_metadata=True)
        if not results.matches:
            return ""
        parts = []
        for match in results.matches:
            if match.score and match.score > 0.7:
                meta = match.metadata or {}
                parts.append(f"- Past query: {meta.get('query', '')}\n  Summary: {meta.get('summary', '')}")
        return "\n".join(parts) if parts else ""
    except Exception:
        return ""
