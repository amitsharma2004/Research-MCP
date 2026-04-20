"""Turn past low-rated feedback into a system-prompt addendum."""
from __future__ import annotations

from .store import get_low_rated_runs


async def get_feedback_context(query: str) -> str:
    rows = await get_low_rated_runs(query=query, threshold=3.0, limit=5)
    if not rows:
        return ""
    patterns = []
    for r in rows:
        correction = (r.get("correction") or "").strip()
        if correction:
            patterns.append(f"- (rating {r['rating']}/5) {correction}")
        else:
            patterns.append(f"- (rating {r['rating']}/5) Prior run on '{r['query']}' was rated low.")
    body = "\n".join(patterns[:5])
    return (
        "Past issues to avoid (extracted from user feedback on similar queries):\n"
        f"{body}\n"
        "Explicitly address these weaknesses in your next answer."
    )
