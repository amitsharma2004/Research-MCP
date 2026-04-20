"""FastAPI entrypoint for the Research Agent."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import config
from agent.core import run_research
from feedback.store import init_db, save_feedback
from schemas.output import ResearchOutput


class ResearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=2000)


class FeedbackRequest(BaseModel):
    run_id: str
    rating: int = Field(ge=1, le=5)
    correction: Optional[str] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    config.validate_startup()
    await init_db()
    yield


app = FastAPI(
    title="Lumic Research Agent",
    version="0.1.0",
    description="Autonomous research agent (LangChain + MCP + Claude Sonnet 4.5).",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://insight-engine-five.vercel.app",
        "http://localhost:8080",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok", "model": config.GROQ_MODEL}


@app.post("/research", response_model=ResearchOutput)
async def research(req: ResearchRequest) -> ResearchOutput:
    try:
        return await run_research(req.query)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"agent failed: {exc}")


@app.post("/feedback")
async def feedback(req: FeedbackRequest):
    # We need the original query to retrieve feedback later by similarity.
    # Look it up from vector memory if available; fall back to empty string.
    query_text = ""
    try:
        from memory.vector_store import _get_collection
        col = _get_collection()
        if col is not None:
            res = col.get(ids=[req.run_id])
            metas = res.get("metadatas") or []
            if metas:
                query_text = str(metas[0].get("query", "") or "")
    except Exception:
        query_text = ""

    try:
        await save_feedback(
            run_id=req.run_id,
            query=query_text,
            rating=req.rating,
            correction=req.correction,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"could not store feedback: {exc}")
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    import os
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
