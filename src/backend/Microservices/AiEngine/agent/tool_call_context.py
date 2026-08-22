"""Per-tool-call ContextVar for correlating MCP requests with LangChain tool ids."""
from __future__ import annotations

from contextvars import ContextVar, Token

_tool_call_id: ContextVar[str | None] = ContextVar("tool_call_id", default=None)


def get_tool_call_id() -> str | None:
    value = _tool_call_id.get()
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def set_tool_call_id(value: str | None) -> Token:
    text = str(value).strip() if value else None
    return _tool_call_id.set(text or None)


def reset_tool_call_id(token: Token) -> None:
    _tool_call_id.reset(token)
