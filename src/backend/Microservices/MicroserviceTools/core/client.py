"""Low-level call to the upstream EntityDesigner MCP."""
from __future__ import annotations

import json
from typing import Any

from langchain_mcp_adapters.client import MultiServerMCPClient

import settings
from core.request_headers import incoming_header
from core.upstream_call_log import UpstreamCallTimer, write_upstream_call_log


async def call_tool(
    url=None,
    input=None,
    tool=None,
    *,
    headers: dict[str, str] | None = None,
):
    url = url or settings.ENTITY_DESIGNER_MCP_URL
    connection: dict[str, Any] = {
        "url": url,
        "transport": settings.MCP_CLIENT_TRANSPORT,
    }
    if headers:
        connection["headers"] = headers

    timer = UpstreamCallTimer()
    logged = False
    call_id = incoming_header("x-tool-call-id")
    try:
        client = MultiServerMCPClient(
            {
                settings.MCP_CLIENT_SERVER_NAME: connection,
            }
        )
        tools = await client.get_tools()
        specific_tool = next((t for t in tools if t.name == tool), None)
        if specific_tool is None:
            available = sorted(t.name for t in tools)
            matches = [name for name in available if tool and tool in name]
            hint = f" Similar: {matches}" if matches else ""
            raise LookupError(
                f"MCP tool '{tool}' not found on upstream server.{hint} "
                f"Available ({len(available)}): {', '.join(available)}"
            )
        result = await specific_tool.ainvoke({"input": input})
        raw_text = result[0]["text"]
        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError:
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
            raise ValueError(f"upstream returned non-JSON: {raw_text!r}") from None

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
