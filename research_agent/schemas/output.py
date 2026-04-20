"""Pydantic v2 output schemas for the Research Agent."""
from datetime import datetime
from typing import List, Literal
from pydantic import BaseModel, Field


class Opportunity(BaseModel):
    title: str
    description: str
    market_size_usd: float
    competition_level: Literal["low", "medium", "high"]
    confidence_score: float = Field(ge=0.0, le=1.0)
    sources: List[str]
    time_to_launch_weeks: int
    next_actions: List[str]


class ResearchOutput(BaseModel):
    query: str
    opportunities: List[Opportunity]
    summary: str
    tool_calls_made: int
    run_id: str
    created_at: datetime
    truncated: bool = False
