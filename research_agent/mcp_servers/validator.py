"""Source-validation MCP server. Cross-checks claims by re-querying the web."""
from __future__ import annotations

from typing import List

from mcp.types import TextContent, Tool

from .base import MCPServer
from .web_search import WebSearchServer


class ValidatorServer(MCPServer):
    name = "validator_server"

    def __init__(self, web_search: WebSearchServer | None = None) -> None:
        self._web = web_search or WebSearchServer()

    def list_tools(self) -> List[Tool]:
        return [
            Tool(
                name="validate_source",
                description=(
                    "Cross-check a factual claim against a source URL by searching "
                    "the web for corroborating evidence. Returns a confidence score "
                    "(0-1) and a brief verdict. Input: claim (str), source_url (str)."
                ),
                inputSchema={
                    "type": "object",
                    "properties": {
                        "claim": {"type": "string"},
                        "source_url": {"type": "string"},
                    },
                    "required": ["claim", "source_url"],
                },
            )
        ]

    async def call_tool(self, name: str, arguments: dict) -> List[TextContent]:
        if name != "validate_source":
            return self._text({"error": f"unknown tool {name}"})
        claim = arguments.get("claim", "")
        source_url = arguments.get("source_url", "")
        # Fetch corroboration via underlying web search
        results = await self._web.call_tool(
            "web_search", {"query": claim, "max_results": 5}
        )
        evidence_text = "\n".join(r.text for r in results if isinstance(r, TextContent))
        # Heuristic confidence: count how many returned hits reference the same domain
        # or otherwise look corroborative. Keep it deterministic & cheap.
        domain = ""
        if "://" in source_url:
            try:
                domain = source_url.split("://", 1)[1].split("/", 1)[0]
            except Exception:
                domain = ""
        domain_hits = evidence_text.lower().count(domain.lower()) if domain else 0
        bullets = evidence_text.count("\n[")
        # Map to [0,1]
        score = min(1.0, 0.3 + 0.1 * bullets + 0.15 * domain_hits)
        verdict = (
            "Strongly corroborated" if score >= 0.75 else
            "Partially corroborated" if score >= 0.5 else
            "Weak corroboration — treat with caution"
        )
        payload = {
            "claim": claim,
            "source_url": source_url,
            "confidence": round(score, 2),
            "verdict": verdict,
            "evidence_preview": evidence_text[:800],
        }
        return self._text(payload)
