"""Service slug → Tools base URL mapping for tool-call log proxy."""
from __future__ import annotations

import re

import settings

TOOL_CALL_SERVICES: dict[str, str] = {
    "appbuilder": settings.MCP_BASE_URL,
    "workspace": settings.WORKSPACE_MCP_BASE_URL,
    "kcs": settings.KCS_MCP_BASE_URL,
    "microservice": settings.MICROSERVICE_MCP_BASE_URL,
    "workdesigner": settings.WORK_DESIGNER_MCP_BASE_URL,
}


def safe_tool_call_id(tool_call_id: str) -> str | None:
    """Sanitize a tool_call_id for path use. Returns None if empty/invalid."""
    safe = re.sub(r"[^\w\-]+", "_", tool_call_id or "").strip("_")
    if not safe:
        return None
    return safe[:200]


def tools_base_url(service: str) -> str | None:
    """Resolve Tools service base URL from a URL slug. None if unknown."""
    key = (service or "").strip().lower()
    base = TOOL_CALL_SERVICES.get(key)
    return base.rstrip("/") if base else None
