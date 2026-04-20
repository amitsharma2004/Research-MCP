"""Score and format the agent's final answer into ResearchOutput."""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime
from typing import Any, List

from schemas.output import Opportunity, ResearchOutput


_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


def _extract_json(text: str) -> dict | None:
    if not text:
        return None
    m = _JSON_BLOCK_RE.search(text)
    candidate = m.group(1) if m else None
    if candidate is None:
        # Try first {...} balanced-ish block
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            candidate = text[start : end + 1]
    if not candidate:
        return None
    try:
        return json.loads(candidate)
    except Exception:
        return None


def _coerce_competition(level: Any) -> str:
    s = str(level or "").strip().lower()
    if s in {"low", "medium", "high"}:
        return s
    if "low" in s:
        return "low"
    if "high" in s:
        return "high"
    return "medium"


def _coerce_opportunity(o: dict) -> Opportunity | None:
    try:
        return Opportunity(
            title=str(o.get("title", "Untitled opportunity"))[:200],
            description=str(o.get("description", "")),
            market_size_usd=float(o.get("market_size_usd", 0) or 0),
            competition_level=_coerce_competition(o.get("competition_level")),
            confidence_score=max(0.0, min(1.0, float(o.get("confidence_score", 0.5) or 0.5))),
            sources=[str(s) for s in (o.get("sources") or [])][:10],
            time_to_launch_weeks=int(o.get("time_to_launch_weeks", 12) or 12),
            next_actions=[str(a) for a in (o.get("next_actions") or [])][:10],
        )
    except Exception as exc:
        print(f"[synthesizer] dropped malformed opportunity: {exc}")
        return None


def synthesize(
    query: str,
    final_text: str,
    tool_calls_made: int,
    truncated: bool = False,
) -> ResearchOutput:
    payload = _extract_json(final_text) or {}
    opps_raw: List[dict] = payload.get("opportunities") or []
    opportunities = [o for o in (_coerce_opportunity(o) for o in opps_raw) if o]
    summary = str(payload.get("summary") or final_text.strip()[:1200])
    return ResearchOutput(
        query=query,
        opportunities=opportunities,
        summary=summary,
        tool_calls_made=tool_calls_made,
        run_id=str(uuid.uuid4()),
        created_at=datetime.utcnow(),
        truncated=truncated,
    )
