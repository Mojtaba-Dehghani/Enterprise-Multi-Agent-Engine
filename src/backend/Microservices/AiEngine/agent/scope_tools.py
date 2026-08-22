"""Local (non-MCP) tools for execution resource scope."""
from __future__ import annotations

import json

from langchain_core.tools import tool

from utils.execution_scope import apply_scope, get_execution_scope, get_scope_info
from utils.resource_types import ALLOWED_RESOURCE_TYPES, ResourceType, coerce_resource_type
from utils.scope_resolver import is_valid_resource_ref_id


def _fail(error: str) -> str:
    return json.dumps({"success": False, "error": error}, ensure_ascii=False)


@tool
def set_resource_scope(resource_type: ResourceType, resource_ref_id: str) -> str:
    """Set MCP ``resource-type`` / ``resource-ref-id`` for subsequent tool calls in this run.

    Call whenever the Studio resource you will use next is different from the current
    scope — including:
    - After a successful ``create_*`` (use the returned type + guid, prefer
      ``createdResource`` when present)
    - After get/list, before list/get/mutate against another existing resource

    For page/layout UI design, keep scope on ``page``/``layout`` — do not switch
    to ``component`` using the backing component guid.

    Safe to call again with the same type/id (no-op).

    Args:
        resource_type: Studio wire type (``app``, ``page``, ``component``, …).
        resource_ref_id: GUID of that resource (page/layout catalog guid, not
            backing component guid, when designing page/layout UI).
    """
    rtype = coerce_resource_type(resource_type)
    if rtype is None:
        allowed = ", ".join(sorted(ALLOWED_RESOURCE_TYPES))
        return _fail(
            f"Invalid resource_type {resource_type!r}. Allowed: {allowed}"
        )
    resource_ref_id = (resource_ref_id or "").strip()
    if not is_valid_resource_ref_id(resource_ref_id):
        return _fail(
            "Invalid resource_ref_id: expected a non-null UUID"
        )

    scope = get_execution_scope()
    if scope is None:
        return _fail("No active execution scope for this run")

    previous = {
        "resource_type": scope.resource_type,
        "resource_ref_id": scope.resource_ref_id,
    }
    apply_scope(
        rtype,
        resource_ref_id,
        reason="agent:set_resource_scope",
    )
    return json.dumps(
        {
            "success": True,
            "previous": previous,
            "current": {
                "resource_type": scope.resource_type,
                "resource_ref_id": scope.resource_ref_id,
            },
            "entry": {
                "resource_type": scope.entry_type,
                "resource_ref_id": scope.entry_id,
            },
        },
        ensure_ascii=False,
    )


@tool
def get_resource_scope() -> str:
    """Return the current MCP resource scope (``resource-type`` + ``resource-ref-id``) for this run.

    Use when unsure what the active Studio resource context is. get/list tools do
    not change scope by themselves.
    """
    return json.dumps(get_scope_info(), ensure_ascii=False)


SCOPE_TOOLS = [set_resource_scope, get_resource_scope]
