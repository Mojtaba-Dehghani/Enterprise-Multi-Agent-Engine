"""Forward incoming HTTP headers to MCP tool calls via ContextVar."""
from __future__ import annotations

from collections.abc import Mapping
from contextlib import contextmanager
from contextvars import ContextVar

import settings

_request_headers: ContextVar[dict[str, str] | None] = ContextVar(
    "request_headers",
    default=None,
)


def _lookup_header(headers: Mapping[str, str], name: str) -> str | None:
    target = name.lower()
    for key, value in headers.items():
        if key.lower() == target and value:
            return value
    return None


def extract_forward_headers(source: Mapping[str, str]) -> dict[str, str]:
    """Pick configured headers from an incoming HTTP request."""
    forwarded: dict[str, str] = {}
    for name in settings.MCP_FORWARD_HEADERS:
        value = _lookup_header(source, name)
        if value is not None:
            forwarded[name] = value
    return forwarded


def get_request_headers() -> dict[str, str]:
    return dict(_request_headers.get() or {})


def get_effective_mcp_headers() -> dict[str, str]:
    """Forwarded HTTP headers merged with the active execution scope."""
    from utils.execution_scope import merge_scope_headers

    return merge_scope_headers(get_request_headers())


@contextmanager
def augment_request_headers(extra: Mapping[str, str] | None = None):
    """Merge *extra* headers into the current forwarded MCP header set.

    Use inside agent runs (especially streaming) so headers stay active for the
  full duration of tool calls — the HTTP middleware context may exit before the
    SSE generator finishes.
    """
    current = dict(_request_headers.get() or {})
    if extra:
        for key, value in extra.items():
            if value:
                current[key] = value
    token = _request_headers.set(current)
    try:
        yield
    finally:
        _request_headers.reset(token)


@contextmanager
def forward_request_headers(headers: Mapping[str, str] | None):
    token = _request_headers.set(dict(headers) if headers else {})
    try:
        yield
    finally:
        _request_headers.reset(token)
