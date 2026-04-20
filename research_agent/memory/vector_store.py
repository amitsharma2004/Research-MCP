"""ChromaDB-backed memory of past agent runs — ONNX download disabled."""
from __future__ import annotations

from datetime import datetime


async def store_run(run_id: str, query: str, summary: str) -> None:
    """No-op: vector memory disabled to avoid ONNX model download."""
    pass


async def retrieve_similar_runs(query: str, top_k: int = 2) -> str:
    """No-op: vector memory disabled to avoid ONNX model download."""
    return ""


def _get_collection():
    return None
