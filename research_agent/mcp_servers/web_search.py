"""Web search MCP server backed by Tavily."""
from __future__ import annotations

from typing import List

from mcp.types import TextContent, Tool
from tavily import TavilyClient

from .base import MCPServer
import config


class WebSearchServer(MCPServer):
    name = "web_search_server"

    def __init__(self, api_key: str | None = None) -> None:
        key = api_key or config.TAVILY_API_KEY
        if not key:
            raise RuntimeError("TAVILY_API_KEY is required for WebSearchServer")
        self._client = TavilyClient(api_key=key)

    def list_tools(self) -> List[Tool]:
        return [
            Tool(
                name="web_search",
                description=(
                    "Search the public web for fresh evidence about a topic. "
                    "Use this to gather market data, competitor info, news, "
                    "and primary sources. Input: query (str), max_results (int, default 5)."
                ),
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "max_results": {"type": "integer", "default": 5},
                    },
                    "required": ["query"],
                },
            )
        ]

    async def call_tool(self, name: str, arguments: dict) -> List[TextContent]:
        if name != "web_search":
            return self._text({"error": f"unknown tool {name}"})
        query = arguments.get("query", "")
        max_results = int(arguments.get("max_results", 5) or 5)
        try:
            resp = self._client.search(
                query=query,
                max_results=max_results,
                search_depth="advanced",
            )
        except Exception as exc:  # pragma: no cover - network failure path
            return self._text({"error": f"tavily failed: {exc}"})

        results = resp.get("results", []) if isinstance(resp, dict) else []
        formatted = []
        for i, r in enumerate(results, 1):
            formatted.append(
                f"[{i}] {r.get('title', 'Untitled')}\n"
                f"    URL: {r.get('url', '')}\n"
                f"    Snippet: {r.get('content', '')[:500]}"
            )
        text = "\n\n".join(formatted) if formatted else "No results."
        return self._text(text)
