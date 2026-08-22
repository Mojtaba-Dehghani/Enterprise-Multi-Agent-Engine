"""Upload MCP — read user-uploaded files by session id.

Mount: /upload/mcp

General-purpose file access for any agent workflow. The frontend uploads a file
via ``@bdp/file-upload``; only the temporary session id travels in the prompt.
This server fetches the raw bytes from the Upload microservice.
"""
from __future__ import annotations

import base64
from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

import settings
from core.upload_client import UploadFetchError, fetch_session_file, fetch_session_text

mcp = FastMCP(
    settings.UPLOAD_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

FileFormat = Literal["text", "base64"]


def _ok(data: Any) -> dict[str, Any]:
    return {"success": True, "data": data}


def _err(message: str) -> dict[str, Any]:
    return {"success": False, "error": message}


@mcp.tool()
async def read_uploaded_file(
    sessionId: str,
    format: FileFormat = "text",
    encoding: str = "utf-8",
):
    """
    Read a user-uploaded file by its upload session id.

    Use when the prompt lists an uploaded file (session id only — never paste file
    content yourself). Works for any file type: OpenAPI/Swagger JSON, YAML, images,
    etc.

    Parameters:
      - sessionId (required): upload session id from the user's prompt.
      - format (optional): ``text`` (default) returns decoded UTF-8 text;
        ``base64`` returns raw bytes as a base64 string (for binary files).
      - encoding (optional): text decoding charset when format is ``text``.
        Default ``utf-8`` (BOM is stripped).

    Returns:
      {"success": true, "data": {"content": "...", "format": "text"|"base64"}}
      {"success": false, "error": "..."}

    Read-only. No mutation.
    """
    sid = (sessionId or "").strip()
    if not sid:
        return _err("sessionId is required")

    try:
        if format == "base64":
            raw = await fetch_session_file(sid)
            return _ok({"content": base64.b64encode(raw).decode("ascii"), "format": "base64"})
        content = await fetch_session_text(sid, encoding=encoding)
        return _ok({"content": content, "format": "text"})
    except UploadFetchError as e:
        return _err(f"Could not read uploaded file: {e}")


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
