"""Middleware: return tool errors to the agent as readable ToolMessages."""
from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from typing import Any

from langchain.agents.middleware import wrap_tool_call
from langchain.messages import ToolMessage
from langchain.tools.tool_node import ToolCallRequest

from agent.tool_call_context import reset_tool_call_id, set_tool_call_id


def _tool_call_id(request: ToolCallRequest) -> str:
    tool_call = getattr(request, "tool_call", None) or {}
    if isinstance(tool_call, dict):
        return str(tool_call.get("id") or "")
    return str(getattr(tool_call, "id", "") or "")


def _tool_name(request: ToolCallRequest) -> str:
    tool_call = getattr(request, "tool_call", None) or {}
    if isinstance(tool_call, dict):
        return str(tool_call.get("name") or "unknown")
    name = getattr(request, "name", None)
    return str(name or getattr(tool_call, "name", None) or "unknown")


def _parse_tool_content(content: Any) -> dict[str, Any] | None:
    if content is None:
        return None
    if isinstance(content, dict):
        return content
    text = str(content).strip()
    if not text:
        return None
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def tool_response_success(content: Any, *, status: str | None = None) -> bool:
    """True unless the tool payload reports ``success: false`` (MCP contract)."""
    if status == "error":
        return False
    parsed = _parse_tool_content(content)
    if not parsed:
        return True
    if "success" in parsed:
        return parsed["success"] is not False
    if parsed.get("isSuccessful") is False:
        return False
    data = parsed.get("data")
    if isinstance(data, dict) and data.get("isSuccessful") is False:
        return False
    return True


def is_tool_failure(content: Any, *, status: str | None = None) -> bool:
    """True when a tool response represents a business/upstream failure."""
    return not tool_response_success(content, status=status)


def tool_failure_message(content: Any, *, status: str | None = None) -> str | None:
    """Human-readable message when ``success: false`` (or status=error)."""
    if not is_tool_failure(content, status=status):
        return None
    parsed = _parse_tool_content(content)
    if parsed:
        msg = parsed.get("error") or parsed.get("message")
        data = parsed.get("data")
        if isinstance(data, dict):
            if not msg:
                msg = data.get("message")
            sub_statuses = data.get("subStatuses")
            if not msg and isinstance(sub_statuses, list) and sub_statuses:
                first = sub_statuses[0]
                if isinstance(first, dict):
                    msg = first.get("message")
        if msg:
            return str(msg)
    return "Tool failed"


def tool_end_success(output: Any) -> tuple[bool, str | None]:
    """Return (success, error_message) for a tool-end callback / stream event output."""
    status = getattr(output, "status", None)
    content = getattr(output, "content", output)
    ok = tool_response_success(content, status=status)
    if ok:
        return True, None
    return False, tool_failure_message(content, status=status)


def _as_tool_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, dict):
        return json.dumps(content, ensure_ascii=False)
    return str(content)


def _format_exception(tool_name: str, error: Exception | str) -> str:
    return json.dumps(
        {"success": False, "error": str(error), "tool": tool_name},
        ensure_ascii=False,
    )


def _tool_response_fields(
    result: Any,
) -> tuple[Any, str | None, str | None, str | None] | None:
    """Return tool-response fields when *result* is a ToolMessage-like object."""
    if not hasattr(result, "content"):
        return None
    return (
        result.content,
        getattr(result, "status", None),
        getattr(result, "tool_call_id", None),
        getattr(result, "name", None),
    )


@wrap_tool_call
async def surface_tool_errors(
    request: ToolCallRequest,
    handler: Callable[[ToolCallRequest], Awaitable[Any]],
) -> Any:
    """Catch tool exceptions and mark business failures with status=error."""
    tool_name = _tool_name(request)
    call_id = _tool_call_id(request)
    token = set_tool_call_id(call_id or None)

    try:
        try:
            result = await handler(request)
        except Exception as exc:
            return ToolMessage(
                content=_format_exception(tool_name, exc),
                tool_call_id=call_id,
                status="error",
            )

        fields = _tool_response_fields(result)
        if fields is None:
            return result

        content, status, result_call_id, name = fields
        if is_tool_failure(content, status=status):
            return ToolMessage(
                content=_as_tool_content(content),
                tool_call_id=result_call_id or call_id,
                status="error",
                name=name,
            )

        return result
    finally:
        reset_tool_call_id(token)
