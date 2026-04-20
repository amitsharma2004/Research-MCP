# Lumic Research Agent

An autonomous **Research Agent** built for [Lumic.ai](https://lumic.ai)-style automated business pipelines. Given a natural-language query like _"Find 3 validated SaaS opportunities in Southeast Asia"_, it runs a **ReAct loop** (think → act → observe → repeat) over multiple **MCP (Model Context Protocol) servers**, decides on its own when it has gathered enough cross-validated evidence, and returns a strictly typed Pydantic JSON object describing the opportunities. A feedback endpoint lets downstream operators rate runs; subsequent runs automatically pull in lessons learned from low-rated past attempts via a vector-memory + prompt-refiner loop. This is designed to slot into a larger autonomous business-creation pipeline as the "evidence-gathering" stage that feeds opportunity scoring, validation, and incorporation steps downstream.

## Architecture

```
                +--------------------------+
   query  --->  |        FastAPI           |  <---  feedback (rating + correction)
                |  /research  /feedback    |
                +-------------+------------+
                              |
                              v
                +-------------+------------+
                |   Agent (ReAct, Claude   |
                |   Sonnet 4.5, max 8 it.) |
                |                          |
                |  prompt = base           |
                |         + planner        |
                |         + feedback_ctx   |  <--- SQLite (feedback)
                |         + past_runs_ctx  |  <--- ChromaDB (run_memory)
                +------+------+------+-----+
                       |      |      |
                       v      v      v
                +------+--+ +-+----+ +-+--------+
                |web_searc| |retrie| |validate_ |
                |h (Tavily| |ve_doc| |source    |
                |MCP)     | |s     | |(MCP)     |
                +---------+ |(Chrom| +----------+
                            |a MCP)|
                            +------+
                                |
                                v
                         +------+------+
                         | Synthesizer |
                         | -> Pydantic |
                         | ResearchOut |
                         +-------------+
```

## Setup

```bash
git clone <this-repo> research_agent && cd research_agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env and set ANTHROPIC_API_KEY + TAVILY_API_KEY
python main.py            # or: uvicorn main:app --reload --port 8000
```

## Example requests

Run a research query:

```bash
curl -X POST http://localhost:8000/research \
  -H "Content-Type: application/json" \
  -d '{"query": "Find SaaS opportunities in EdTech for India"}'
```

Submit feedback on a run:

```bash
curl -X POST http://localhost:8000/feedback \
  -H "Content-Type: application/json" \
  -d '{"run_id": "REPLACE_WITH_RUN_ID", "rating": 2, "correction": "Market sizing was outdated; cite 2024+ sources only."}'
```

Health check:

```bash
curl http://localhost:8000/health
```

## How the feedback loop works

When you POST to `/feedback`, the rating + correction is stored in SQLite alongside the original query (looked up from vector memory by `run_id`). On every subsequent `/research` call, `feedback/refiner.py` pulls **low-rated past runs whose queries overlap the new query** and injects them into the system prompt as a "Past issues to avoid" block — so the agent literally reads its own bad reviews before it acts. In parallel, `memory/vector_store.py` injects the summaries of the 2 most semantically similar past runs as additional context, giving the agent continuity across sessions.

## How this plugs into a Lumic-style pipeline

This agent is the **discovery stage** of an autonomous business factory. Upstream, a planner schedules research queries (by vertical, geography, trend signal). Downstream, the typed `ResearchOutput.opportunities` array is consumed by:
1. an **opportunity scorer** that ranks by `confidence_score × market_size_usd / time_to_launch_weeks`,
2. a **validator agent** that runs deeper diligence on the top-K,
3. a **builder agent** that triggers landing-page + MVP generation for the winners.
Because every output is a strict Pydantic model and every run gets a `run_id` + feedback channel, downstream systems can close the loop: when a generated business underperforms, that signal feeds back into `/feedback`, sharpening future discovery without retraining.
