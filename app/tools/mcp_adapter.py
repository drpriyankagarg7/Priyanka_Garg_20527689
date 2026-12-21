"""Optional FastMCP adapter.

Exposes exactly the allowlisted read-only tools from the registry --
nothing more (AGENTS.md section 3). Raises clearly if fastmcp is not
installed; nothing in the core path imports this module.
"""

from __future__ import annotations

from app.tools.registry import TOOL_REGISTRY, call_tool

try:
    from fastmcp import FastMCP
except ImportError:  # optional dependency
    FastMCP = None


def build_server():
    if FastMCP is None:
        raise RuntimeError("fastmcp is not installed")
    server = FastMCP("fintrust-evidence")
    for name in TOOL_REGISTRY:

        def _make(tool_name: str):
            def _wrapped(**kwargs):
                return call_tool(tool_name, **kwargs).model_dump()

            _wrapped.__name__ = tool_name
            return _wrapped

        server.tool(name=name)(_make(name))
    return server
