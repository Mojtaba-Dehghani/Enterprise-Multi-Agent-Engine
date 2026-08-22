"""Thin client around the Figma REST API (https://www.figma.com/developers/api).

Authenticates with a Figma personal access token (``X-Figma-Token``) so the
AppBuilder Figma MCP server can read design data from a file the token owner can
access — no Figma Desktop / Dev Mode server required.
"""
from __future__ import annotations

import re
from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx

import settings
from core.request_headers import incoming_figma_token, incoming_figma_url

# Figma node ids appear as "1-23" inside URLs but the REST API expects "1:23".
_FILE_KEY_RE = re.compile(r"/(?:file|design|proto)/([0-9A-Za-z]+)")


class FigmaConfigError(RuntimeError):
    """Raised when the Figma token / target is missing or malformed."""


def normalize_node_id(node_id: str | None) -> str | None:
    if not node_id:
        return None
    return node_id.strip().replace("-", ":")


def parse_figma_url(url: str) -> tuple[str | None, str | None]:
    """Extract ``(fileKey, nodeId)`` from a Figma file/design/proto URL."""
    if not url:
        return None, None
    file_key: str | None = None
    match = _FILE_KEY_RE.search(url)
    if match:
        file_key = match.group(1)
    node_id: str | None = None
    query = parse_qs(urlparse(url).query)
    raw_node = query.get("node-id") or query.get("node_id")
    if raw_node:
        node_id = normalize_node_id(raw_node[0])
    return file_key, node_id


def resolve_target(
    *,
    figmaUrl: str | None = None,
    fileKey: str | None = None,
    nodeId: str | None = None,
) -> tuple[str, str | None]:
    """Resolve the effective ``(fileKey, nodeId)`` from mixed inputs.

    Explicit ``fileKey`` / ``nodeId`` win over anything parsed from ``figmaUrl``.
    When ``figmaUrl`` is omitted, falls back to the ``x-figma-url`` MCP header
    (set by AiEngine from the user's prompt).
    Raises :class:`FigmaConfigError` when no file key can be determined.
    """
    effective_url = figmaUrl or incoming_figma_url()
    url_key, url_node = parse_figma_url(effective_url or "")
    key = fileKey or url_key
    node = normalize_node_id(nodeId) or url_node
    if not key:
        raise FigmaConfigError(
            "No Figma file key. Pass figmaUrl=<file/design URL> or fileKey=<key>."
        )
    return key, node


def _auth_headers() -> dict[str, str]:
    # Token comes per-request via x-figma-token (figma_token in the API request).
    token = incoming_figma_token()
    if not token:
        raise FigmaConfigError(
            "No Figma token. Pass figma_token in the request (Figma → Settings → "
            "Security → Personal access tokens)."
        )
    # Personal access tokens use X-Figma-Token; OAuth tokens use Bearer.
    if settings.FIGMA_TOKEN_SCHEME.lower() == "bearer":
        return {"Authorization": f"Bearer {token}"}
    return {"X-Figma-Token": token}


async def figma_get(path: str, params: dict[str, Any] | None = None) -> Any:
    """GET ``{FIGMA_API_BASE_URL}{path}`` with auth, returning parsed JSON.

    Raises :class:`httpx.HTTPStatusError` on non-2xx so callers can surface the
    Figma error body to the agent.
    """
    headers = _auth_headers()
    url = f"{settings.FIGMA_API_BASE_URL.rstrip('/')}{path}"
    async with httpx.AsyncClient(timeout=settings.FIGMA_HTTP_TIMEOUT) as client:
        response = await client.get(url, headers=headers, params=params)
        response.raise_for_status()
        return response.json()
