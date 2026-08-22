"""Extract LangChain tool_call_id from astream_events payloads."""
from __future__ import annotations

from typing import Any


def extract_stream_tool_call_id(event: dict[str, Any] | None) -> str | None:
    """Best-effort tool_call_id from a LangGraph/LangChain stream event."""
    if not event:
        return None

    meta = event.get("metadata") or {}
    if isinstance(meta, dict):
        for key in ("langgraph_tool_call_id", "tool_call_id"):
            value = meta.get(key)
            if value:
                return str(value)

    data = event.get("data") or {}
    if not isinstance(data, dict):
        data = {}

    output = data.get("output")
    if output is not None:
        value = getattr(output, "tool_call_id", None)
        if value:
            return str(value)
        if isinstance(output, dict):
            value = output.get("tool_call_id")
            if value:
                return str(value)

    inp = data.get("input")
    if isinstance(inp, dict):
        for key in ("tool_call_id", "id"):
            value = inp.get(key)
            if value and isinstance(value, str) and value.startswith(("call_", "toolu_")):
                return value

    tags = event.get("tags") or []
    if isinstance(tags, list):
        for tag in tags:
            if isinstance(tag, str) and tag.startswith("tool_call_id:"):
                return tag.split(":", 1)[1].strip() or None

    try:
        from agent.tool_call_context import get_tool_call_id

        return get_tool_call_id()
    except Exception:
        return None
