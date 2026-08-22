"""Platform hooks: update MCP scope after successful create_* tools."""
from __future__ import annotations

from typing import Any

from utils.execution_scope import apply_scope, get_execution_scope
from utils.scope_resolver import resolve_scope_after_create


def handle_tool_start(tool_name: str, tool_input: Any) -> None:
    """No-op — entry scope from request headers; create_* and set_resource_scope update it."""
    _ = (tool_name, tool_input)


def handle_tool_end(tool_name: str, tool_output: Any) -> None:
    """Apply platform scope after successful create_* tools only.

    Intentional pivots use the local ``set_resource_scope`` tool (not hooks).
    """
    resolved = resolve_scope_after_create(tool_name, tool_output)
    if not resolved:
        return
    resource_type, resource_ref_id, reason = resolved
    apply_scope(resource_type, resource_ref_id, reason=reason)


def current_scope_snapshot() -> dict[str, str]:
    scope = get_execution_scope()
    if scope is None:
        return {}
    return {
        "resource_type": scope.resource_type,
        "resource_ref_id": scope.resource_ref_id,
    }
