"""Studio resource types for MCP execution scope headers."""
from __future__ import annotations

from typing import Literal, get_args

ResourceType = Literal[
    "project",
    "product",
    "app",
    "api",
    "page",
    "layout",
    "component",
    "microservice",
    "bounded_context",
    "entity",
    "api_group",
    "application_service",
    "workflow",
    "case_type",
]

ALLOWED_RESOURCE_TYPES: frozenset[str] = frozenset(get_args(ResourceType))


def coerce_resource_type(value: ResourceType | str) -> str | None:
    """Return wire string if *value* is a known resource type, else None."""
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if raw in ALLOWED_RESOURCE_TYPES:
        return raw
    return None
