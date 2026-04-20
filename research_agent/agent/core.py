"""Build and run the tool-calling research agent."""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import BaseTool

import config
from agent.planner import PLANNER_INSTRUCTION
from agent.synthesizer import synthesize
from feedback.refiner import get_feedback_context
from memory.vector_store import retrieve_similar_runs, store_run
from mcp_servers.web_search import WebSearchServer
from mcp_servers.validator import ValidatorServer
from schemas.output import ResearchOutput


SYSTEM_TEMPLATE = """You are an autonomous research agent for a business intelligence pipeline.

Your job: given a query, gather evidence from multiple sources and identify validated business opportunities.

Rules:
- Call 2-3 tools maximum, then immediately write your Final Answer
- Do NOT keep searching after you have results from 2 tools
- Return your final answer as valid JSON matching the ResearchOutput schema

{planner}

{feedback_context}

{past_runs_context}

After gathering evidence, you MUST return ONLY a raw JSON object (no markdown, no code blocks) with this exact shape:
{{
  "opportunities": [
    {{
      "title": "...",
      "description": "...",
      "market_size_usd": 0,
      "competition_level": "low|medium|high",
      "confidence_score": 0.0,
      "sources": ["url1", "url2"],
      "time_to_launch_weeks": 0,
      "next_actions": ["...", "..."]
    }}
  ],
  "summary": "1-3 sentence executive summary"
}}"""


def _build_tools() -> List[BaseTool]:
    web = WebSearchServer()
    validator = ValidatorServer(web_search=web)
    tools: List[BaseTool] = []
    tools.extend(web.to_langchain_tools())
    tools.extend(validator.to_langchain_tools())
    return tools


def _build_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model=config.GROQ_MODEL,
        temperature=0,
        api_key=config.GROQ_API_KEY,
        base_url=config.GROQ_BASE_URL,
        max_tokens=4096,
    )


async def build_agent(query: str) -> Tuple[AgentExecutor, Dict[str, str]]:
    """Construct an AgentExecutor with feedback + memory injected into prompt."""
    feedback_context = await get_feedback_context(query)
    past_runs_context = await retrieve_similar_runs(query, top_k=2)

    tools = _build_tools()
    llm = _build_llm()

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_TEMPLATE),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ]).partial(
        planner=PLANNER_INSTRUCTION,
        feedback_context=feedback_context or "",
        past_runs_context=past_runs_context or "",
    )

    agent = create_tool_calling_agent(llm=llm, tools=tools, prompt=prompt)
    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        max_iterations=config.MAX_AGENT_ITERATIONS,
        handle_parsing_errors=True,
        return_intermediate_steps=True,
        verbose=True,
    )
    return executor, {"feedback_context": feedback_context, "past_runs_context": past_runs_context}


async def run_research(query: str) -> ResearchOutput:
    executor, _ctx = await build_agent(query)
    result: Dict[str, Any] = await executor.ainvoke({"input": query})

    intermediate = result.get("intermediate_steps") or []
    tool_calls_made = len(intermediate)
    truncated = tool_calls_made >= config.MAX_AGENT_ITERATIONS
    final_text = str(result.get("output") or "")

    output = synthesize(
        query=query,
        final_text=final_text,
        tool_calls_made=tool_calls_made,
        truncated=truncated,
    )
    # Persist to vector memory (best-effort)
    await store_run(run_id=output.run_id, query=query, summary=output.summary)
    return output
