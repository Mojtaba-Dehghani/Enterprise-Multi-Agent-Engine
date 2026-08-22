"""Normalized upstream responses for MCP tool handlers."""
from __future__ import annotations

import json

from core.client import call_tool
from core.request_headers import incoming_mcp_headers
import settings

MCP_URL = settings.ENTITY_DESIGNER_MCP_URL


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
