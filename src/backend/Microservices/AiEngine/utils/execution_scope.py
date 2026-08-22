"""Current resource scope for MCP headers.

Scope is initialized from forwarded HTTP headers at run start. After a
successful ``create_*`` tool, platform hooks update it to the new resource.

Working on **existing** resources assumes the frontend already sent the
correct ``resource-type`` / ``resource-ref-id`` in the request.
"""
from __future__ import annotations

import logging
from collections.abc import Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class ExecutionScope:
    resource_type: str
    resource_ref_id: str
    entry_type: str
    entry_id: str

    def set(self, resource_type: str, resource_ref_id: str) -> None:
        if resource_type and resource_ref_id:
            self.resource_type = resource_type
            self.resource_ref_id = resource_ref_id

    def as_headers(self) -> dict[str, str]:
        if not self.resource_type or not self.resource_ref_id:
            return {}
        return {
            "resource-type": self.resource_type,
            "resource-ref-id": self.resource_ref_id,
        }


_scope: ContextVar[ExecutionScope | None] = ContextVar("execution_scope", default=None)


def _header(headers: Mapping[str, str], name: str) -> str:
    target = name.lower()
    for key, value in headers.items():
        if key.lower() == target and value:
            return value
    return ""


def get_execution_scope() -> ExecutionScope | None:
    return _scope.get()


def apply_scope(
    resource_type: str,
    resource_ref_id: str,
    *,
    reason: str = "",
) -> bool:
    """Set current scope if changed. Returns True when scope was updated."""
    scope = get_execution_scope()
    if scope is None:
        return False
    resource_type = resource_type.strip()
    resource_ref_id = resource_ref_id.strip()
    if not resource_type or not resource_ref_id:
        return False
    if scope.resource_type == resource_type and scope.resource_ref_id == resource_ref_id:
        return False
    scope.set(resource_type, resource_ref_id)
    logger.info(
        "scope -> %s/%s%s",
        resource_type,
        resource_ref_id,
        f" ({reason})" if reason else "",
    )
    return True


def set_scope(resource_type: str, resource_ref_id: str) -> dict[str, Any]:
    """Legacy helper — used by tests."""
    scope = get_execution_scope()
    if scope is None:
        return {"success": False, "error": "No active execution scope for this run"}
    previous = {
        "resource_type": scope.resource_type,
        "resource_ref_id": scope.resource_ref_id,
    }
    apply_scope(resource_type, resource_ref_id)
    return {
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
    }


def get_scope_info() -> dict[str, Any]:
    scope = get_execution_scope()
    if scope is None:
        return {"success": False, "error": "No active execution scope for this run"}
    return {
        "success": True,
        "current": {
            "resource_type": scope.resource_type,
            "resource_ref_id": scope.resource_ref_id,
        },
        "entry": {
            "resource_type": scope.entry_type,
            "resource_ref_id": scope.entry_id,
        },
    }


@contextmanager
def execution_scope_run(base_headers: Mapping[str, str] | None = None):
    """Initialize scope from forwarded request headers for one agent run."""
    headers = dict(base_headers or {})
    resource_type = _header(headers, "resource-type")
    resource_ref_id = _header(headers, "resource-ref-id")

    state = ExecutionScope(
        resource_type=resource_type,
        resource_ref_id=resource_ref_id,
        entry_type=resource_type,
        entry_id=resource_ref_id,
    )

    token = _scope.set(state)
    try:
        yield state
    finally:
        _scope.reset(token)


def merge_scope_headers(base_headers: Mapping[str, str]) -> dict[str, str]:
    merged = dict(base_headers)
    scope = get_execution_scope()
    if scope:
        merged.update(scope.as_headers())
    return merged
