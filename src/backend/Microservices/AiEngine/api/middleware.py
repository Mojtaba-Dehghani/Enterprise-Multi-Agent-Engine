"""HTTP middleware: forward selected request headers to MCP tool calls.

Implemented as a *pure ASGI* middleware (not Starlette's ``BaseHTTPMiddleware``)
on purpose: ``BaseHTTPMiddleware`` is incompatible with streaming (SSE) responses
when the request body is also consumed — the disconnect listener then receives an
unexpected ``http.request`` and raises
``RuntimeError: Unexpected message received: http.request``. A plain ASGI wrapper
buffers the body once, replays it downstream, and keeps the forwarded-header
context active for the entire streamed response.
"""
from __future__ import annotations

import json

from fastapi import FastAPI
from starlette.datastructures import Headers
from starlette.types import Message, Receive, Scope, Send

from utils.figma import extract_figma_url
from utils.request_headers import extract_forward_headers, forward_request_headers


def _figma_headers_from_body(body: bytes) -> dict[str, str]:
    """Figma headers derived from a JSON request body.

    - x-figma-url: first Figma URL found in the prompt.
    - x-figma-token: per-request Figma token (overrides server FIGMA_API_TOKEN).
    """
    if not body:
        return {}
    try:
        data = json.loads(body)
    except (ValueError, TypeError):
        return {}
    if not isinstance(data, dict):
        return {}

    headers: dict[str, str] = {}
    url = extract_figma_url(data.get("prompt"))
    if url:
        headers["x-figma-url"] = url
    token = data.get("figma_token")
    if token:
        headers["x-figma-token"] = token
    return headers


class ForwardHeadersMiddleware:
    """Capture forwarded headers (+ figma hints from body) for the whole request."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Buffer the request body once so we can both inspect it and replay it
        # to the downstream handler (which parses the JSON body itself).
        buffered: list[Message] = []
        body = b""
        more_body = True
        while more_body:
            message = await receive()
            buffered.append(message)
            if message["type"] == "http.request":
                body += message.get("body", b"")
                more_body = message.get("more_body", False)
            else:  # e.g. http.disconnect before the body finished
                break

        forwarded = extract_forward_headers(Headers(scope=scope))
        # Explicit incoming headers win over values inferred from the body.
        for key, value in _figma_headers_from_body(body).items():
            forwarded.setdefault(key, value)

        async def replay_receive() -> Message:
            if buffered:
                return buffered.pop(0)
            return await receive()

        with forward_request_headers(forwarded):
            await self.app(scope, replay_receive, send)


def register_forward_headers_middleware(app: FastAPI) -> None:
    """Attach the middleware that captures headers for the duration of a request."""
    app.add_middleware(ForwardHeadersMiddleware)
