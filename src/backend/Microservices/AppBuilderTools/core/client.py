"""Low-level call to the upstream AppBuilder Studio MCP."""
from __future__ import annotations

import json
from typing import Any

from langchain_mcp_adapters.client import MultiServerMCPClient

import settings
from core.request_headers import incoming_header
from core.upstream_call_log import UpstreamCallTimer, write_upstream_call_log


def _text_from_call_result(result: Any) -> str:
    """Extract the first text payload from an MCP ``CallToolResult``."""
    content = getattr(result, "content", None) or []
    texts = [
        block.text
        for block in content
        if getattr(block, "type", None) == "text" and getattr(block, "text", None)
    ]
    if not texts:
        raise ValueError(f"upstream returned no text content: {result!r}")
    return texts[0]


def _log_call_id() -> str | None:
    return incoming_header("x-tool-call-id")


async def call_tool(
    url=None,
    input=None,
    tool=None,
    *,
    headers: dict[str, str] | None = None,
):
    """Call one upstream MCP tool using a single short-lived SSE session.

    Opens one session per call (initialize + tools/call) instead of the old
    get_tools + ainvoke path that opened two connections. Sessions are not
    pooled across requests: MCP/anyio cancel scopes are task-bound.

    When ``UPSTREAM_CALL_LOG`` is enabled (default), each call is written as a
    pretty JSON file under ``logs/upstream/{tool_call_id}.json``.
    """
    url = url or settings.USERINTERFACE_MCP_URL
    connection: dict[str, Any] = {
        "url": url,
        "transport": settings.MCP_CLIENT_TRANSPORT,
    }
    if headers:
        connection["headers"] = headers

    timer = UpstreamCallTimer()
    logged = False
    call_id = _log_call_id()
    try:
        client = MultiServerMCPClient(
            {
                settings.MCP_CLIENT_SERVER_NAME: connection,
            }
        )
        async with client.session(settings.MCP_CLIENT_SERVER_NAME) as session:
            result = await session.call_tool(tool, arguments={"input": input})

        if getattr(result, "isError", False):
            error_text = _text_from_call_result(result)
            write_upstream_call_log(
                tool=tool,
                url=url,
                headers=headers,
                input_payload=input,
                error=error_text,
                duration_ms=timer.ms(),
                call_id=call_id,
            )
            logged = True
            raise RuntimeError(error_text)

        raw_text = _text_from_call_result(result)
        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError as e:
            write_upstream_call_log(
                tool=tool,
                url=url,
                headers=headers,
                input_payload=input,
                output=raw_text,
                error=f"upstream returned non-JSON: {raw_text!r}",
                duration_ms=timer.ms(),
                call_id=call_id,
            )
            logged = True
            raise ValueError(f"upstream returned non-JSON: {raw_text!r}") from e

        write_upstream_call_log(
            tool=tool,
            url=url,
            headers=headers,
            input_payload=input,
            output=parsed,
            duration_ms=timer.ms(),
            call_id=call_id,
        )
        logged = True
        return parsed
    except Exception as e:
        if not logged:
            write_upstream_call_log(
                tool=tool,
                url=url,
                headers=headers,
                input_payload=input,
                error=str(e),
                duration_ms=timer.ms(),
                call_id=call_id,
            )
        raise
