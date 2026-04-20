"""Document retrieval MCP server backed by ChromaDB."""
from __future__ import annotations

from typing import List

from mcp.types import TextContent, Tool

from .base import MCPServer
import config


class DocRetrievalServer(MCPServer):
    name = "doc_retrieval_server"
    COLLECTION = "research_knowledge"

    def __init__(self) -> None:
        self._collection = None
        try:
            import chromadb
            self._client = chromadb.PersistentClient(path=config.CHROMA_PERSIST_DIR)
            self._collection = self._client.get_or_create_collection(self.COLLECTION)
        except Exception as exc:  # pragma: no cover
            print(f"[doc_retrieval] WARNING: ChromaDB unavailable: {exc}")

    def list_tools(self) -> List[Tool]:
        return [
            Tool(
                name="retrieve_docs",
                description=(
                    "Retrieve previously indexed research documents/notes from the "
                    "internal knowledge base. Use for prior reports, internal market "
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
        if self._collection is None:
            return self._text("No internal knowledge base available (ChromaDB offline). Skipping.")
        query = arguments.get("query", "")
        top_k = int(arguments.get("top_k", 4) or 4)
        try:
            res = self._collection.query(query_texts=[query], n_results=top_k)
        except Exception as exc:
            return self._text(f"retrieval failed: {exc}")
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        if not docs:
            return self._text("No matching documents in internal knowledge base.")
        chunks = []
        for i, (d, m) in enumerate(zip(docs, metas), 1):
            chunks.append(f"[{i}] meta={m}\n{d[:600]}")
        return self._text("\n\n".join(chunks))
