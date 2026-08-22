"""Normalized upstream responses for MCP tool handlers."""
from __future__ import annotations

import json
from typing import Any

from core.client import call_tool
from core.request_headers import incoming_mcp_headers
import settings

MCP_URL = settings.USERINTERFACE_MCP_URL


def unwrap_upstream_data(result: dict[str, Any]) -> Any:
    """Inner ``data`` field from a normalized ``call_upstream`` result (internal use)."""
    data = result.get("data")
    if isinstance(data, dict) and "data" in data:
        return data["data"]
    return data


def unwrap_upstream_record(result: dict[str, Any]) -> dict[str, Any]:
    """Single record dict from a normalized ``call_upstream`` result (internal use)."""
    data = unwrap_upstream_data(result)
    if isinstance(data, dict) and isinstance(data.get("data"), dict):
        return data["data"]
    if isinstance(data, dict):
        return data
    return {}


def unwrap_upstream_list(result: dict[str, Any]) -> list[dict[str, Any]]:
    """List payload from a normalized ``call_upstream`` result (internal use)."""
    data = result.get("data")
    if isinstance(data, dict):
        inner = data.get("data")
        if isinstance(inner, dict) and isinstance(inner.get("items"), list):
            return [x for x in inner["items"] if isinstance(x, dict)]
        if isinstance(inner, list):
            return [x for x in inner if isinstance(x, dict)]
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    return []


def unwrap_upstream_list_items(data: Any) -> list[dict[str, Any]]:
    """List items from an already-unwrapped upstream ``data`` blob (internal use)."""
    if isinstance(data, dict):
        items = data.get("items") or data.get("Items")
        if isinstance(items, list):
            return [x for x in items if isinstance(x, dict)]
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    return []


async def call_upstream(tool_name: str, payload: dict) -> dict:
    try:
        result = await call_tool(
            url=MCP_URL,
            input=payload,
            tool=tool_name,
            headers=incoming_mcp_headers(),
        )
        if isinstance(result, str):
            result = json.loads(result)
        if isinstance(result, dict) and result.get("isSuccessful") is False:
            message = result.get("message") or "Upstream request failed"
            return {"success": False, "error": message, "data": result}
        return {"success": True, "data": result}
    except Exception as e:
        return {"success": False, "error": str(e)}
