"""Inject per-request HTTP headers into MCP tool calls."""
from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable

from langchain_mcp_adapters.interceptors import MCPToolCallRequest, MCPToolCallResult

from agent.tool_call_context import get_tool_call_id
from utils.request_headers import get_effective_mcp_headers

_TOOL_CALL_ID_HEADER = "x-tool-call-id"


class ForwardRequestHeadersInterceptor:
    async def __call__(
        self,
        request: MCPToolCallRequest,
        handler: Callable[[MCPToolCallRequest], Awaitable[MCPToolCallResult]],
    ) -> MCPToolCallResult:
        headers = dict(get_effective_mcp_headers())
        tool_call_id = get_tool_call_id() or str(uuid.uuid4())
        headers[_TOOL_CALL_ID_HEADER] = tool_call_id
        request = request.override(headers=headers)
        return await handler(request)
