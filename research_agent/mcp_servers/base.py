"""Base class for MCP-style servers exposed as LangChain tools.

This wraps the MCP `Tool` and `TextContent` shapes so each server can be
invoked either via the MCP Python SDK transport layer OR adapted directly
into a LangChain tool for in-process agent use.
"""
from __future__ import annotations

import asyncio
import json
from abc import ABC, abstractmethod
from typing import Any, List, Optional

from mcp.types import TextContent, Tool
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field, create_model


class MCPServer(ABC):
    """Abstract MCP server. Subclasses expose tools to the agent."""

    name: str = "mcp_server"

    @abstractmethod
    def list_tools(self) -> List[Tool]:
        """Return the MCP Tool descriptors this server exposes."""

    @abstractmethod
    async def call_tool(self, name: str, arguments: dict) -> List[TextContent]:
        """Invoke a tool and return MCP TextContent responses."""

    def to_langchain_tools(self) -> List[StructuredTool]:
        """Adapt every MCP tool to a LangChain StructuredTool."""
        lc_tools: List[StructuredTool] = []
        for tool in self.list_tools():
            lc_tools.append(self._adapt_tool(tool))
        return lc_tools

    def to_langchain_tool(self) -> StructuredTool:
        """Convenience: adapt the first/primary tool."""
        tools = self.list_tools()
        if not tools:
            raise RuntimeError(f"{self.name} exposes no tools")
        return self._adapt_tool(tools[0])

    def _adapt_tool(self, tool: Tool) -> StructuredTool:
        server = self
        tool_name = tool.name
        tool_desc = tool.description or tool_name

        # Build a Pydantic model from the MCP inputSchema so LangChain
        # correctly serialises / deserialises every argument.
        args_schema = _schema_to_pydantic(tool_name, tool.inputSchema or {})

        async def _arun(**kwargs: Any) -> str:
            results = await server.call_tool(tool_name, kwargs)
            return "\n".join(r.text for r in results if isinstance(r, TextContent))

        def _run(**kwargs: Any) -> str:
            return asyncio.run(_arun(**kwargs))

        return StructuredTool.from_function(
            name=tool_name,
            description=tool_desc,
            func=_run,
            coroutine=_arun,
            args_schema=args_schema,
        )

    @staticmethod
    def _text(payload: Any) -> List[TextContent]:
        if not isinstance(payload, str):
            payload = json.dumps(payload, indent=2, default=str)
        return [TextContent(type="text", text=payload)]


# ---------------------------------------------------------------------------
# Helper: convert a JSON-Schema object into a Pydantic v2 model
# ---------------------------------------------------------------------------
_TYPE_MAP = {
    "string": str,
    "integer": int,
    "number": float,
    "boolean": bool,
    "array": list,
    "object": dict,
}


def _schema_to_pydantic(tool_name: str, schema: dict) -> type[BaseModel]:
    """Dynamically create a Pydantic BaseModel from a JSON-Schema dict."""
    properties: dict = schema.get("properties") or {}
    required: list = schema.get("required") or []
    fields: dict[str, Any] = {}

    for prop_name, prop_schema in properties.items():
        py_type = _TYPE_MAP.get(prop_schema.get("type", "string"), str)
        default = prop_schema.get("default", ...)
        description = prop_schema.get("description", "")

        if prop_name not in required:
            # Optional field — wrap in Optional and use default if provided
            py_type = Optional[py_type]  # type: ignore[assignment]
            if default is ...:
                default = None

        fields[prop_name] = (py_type, Field(default=default, description=description))

    return create_model(f"{tool_name}_schema", **fields)

