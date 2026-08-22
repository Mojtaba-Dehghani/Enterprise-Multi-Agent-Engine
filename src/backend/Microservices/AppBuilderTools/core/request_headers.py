"""Extract incoming MCP HTTP headers for upstream forwarding."""
from __future__ import annotations

from collections.abc import Mapping

import settings

try:
    from mcp.server.lowlevel.server import request_ctx
except ImportError:  # pragma: no cover
    request_ctx = None  # type: ignore[assignment]


def _lookup_header(headers: Mapping[str, str], name: str) -> str | None:
    target = name.lower()
    for key, value in headers.items():
        if key.lower() == target and value:
            return value
    return None


def extract_forward_headers(source: Mapping[str, str]) -> dict[str, str]:
    forwarded: dict[str, str] = {}
    for name in settings.UPSTREAM_FORWARD_HEADERS:
        value = _lookup_header(source, name)
        if value is not None:
            forwarded[name] = value
    return forwarded


def incoming_mcp_headers() -> dict[str, str]:
    if request_ctx is None:
        return {}
    ctx = request_ctx.get(None)
    if ctx is None or ctx.request is None:
        return {}
    request = ctx.request
    headers = getattr(request, "headers", None)
    if headers is None:
        return {}
    return extract_forward_headers(headers)


def incoming_header(name: str) -> str | None:
    """Read a single header from the current MCP request context."""
    if request_ctx is None:
        return None
    ctx = request_ctx.get(None)
    if ctx is None or ctx.request is None:
        return None
    headers = getattr(ctx.request, "headers", None)
    if headers is None:
        return None
    return _lookup_header(headers, name)


def incoming_figma_url() -> str | None:
    """Figma URL forwarded from AiEngine (x-figma-url header)."""
    return incoming_header("x-figma-url")


def incoming_figma_token() -> str | None:
    """Per-request Figma token forwarded from AiEngine (x-figma-token)."""
    return incoming_header("x-figma-token")
