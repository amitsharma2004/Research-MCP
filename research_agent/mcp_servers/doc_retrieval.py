"""Document retrieval MCP server backed by Pinecone."""
from __future__ import annotations

from typing import List

from mcp.types import TextContent, Tool

from .base import MCPServer
import config


class DocRetrievalServer(MCPServer):
    name = "doc_retrieval_server"

    def __init__(self) -> None:
        self._index = None
        if not config.PINECONE_API_KEY:
            print("[doc_retrieval] WARNING: PINECONE_API_KEY not set, doc retrieval disabled.")
            return
        try:
            from pinecone import Pinecone
            pc = Pinecone(api_key=config.PINECONE_API_KEY)
            self._index = pc.Index(config.PINECONE_INDEX)
        except Exception as exc:
            print(f"[doc_retrieval] WARNING: Pinecone unavailable: {exc}")

    def _embed(self, text: str) -> list[float]:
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

    def list_tools(self) -> List[Tool]:
        return [
            Tool(
                name="retrieve_docs",
                description=(
                    "Retrieve previously indexed research documents/notes from the "
                    "internal knowledge base (Pinecone). Use for prior reports, internal market "
                    "memos, and curated context. Input: query (str), top_k (int, default 4)."
                ),
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "top_k": {"type": "integer", "default": 4},
                    },
                    "required": ["query"],
                },
            )
        ]

    async def call_tool(self, name: str, arguments: dict) -> List[TextContent]:
        if name != "retrieve_docs":
            return self._text({"error": f"unknown tool {name}"})
        if self._index is None:
            return self._text("No internal knowledge base available (Pinecone offline). Skipping.")
        query = arguments.get("query", "")
        top_k = int(arguments.get("top_k", 4) or 4)
        try:
            vector = self._embed(query)
            results = self._index.query(vector=vector, top_k=top_k, include_metadata=True)
            if not results.matches:
                return self._text("No matching documents in internal knowledge base.")
            chunks = []
            for i, match in enumerate(results.matches, 1):
                meta = match.metadata or {}
                chunks.append(
                    f"[{i}] score={match.score:.2f}\n"
                    f"    query: {meta.get('query', '')}\n"
                    f"    summary: {meta.get('summary', '')}"
                )
            return self._text("\n\n".join(chunks))
        except Exception as exc:
            return self._text(f"retrieval failed: {exc}")
