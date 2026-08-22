"""Local scope tool registration helpers (no MCP)."""
from __future__ import annotations

from agent.factory import local_scope_tools
from agent.scope_tools import get_resource_scope, set_resource_scope


def test_local_scope_tools_always_includes_set_and_get():
    tools = local_scope_tools()
    names = {getattr(t, "name", None) or getattr(t, "__name__", None) for t in tools}
    assert "get_resource_scope" in names
    assert "set_resource_scope" in names
    assert get_resource_scope in tools or any(
        getattr(t, "name", None) == "get_resource_scope" for t in tools
    )
    assert set_resource_scope in tools or any(
        getattr(t, "name", None) == "set_resource_scope" for t in tools
    )
