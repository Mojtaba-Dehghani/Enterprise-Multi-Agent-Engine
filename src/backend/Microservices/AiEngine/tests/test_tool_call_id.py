"""Tests for tool_call_id ContextVar, header injection, and stream extraction."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent.mcp_header_interceptor import ForwardRequestHeadersInterceptor  # noqa: E402
from agent.tool_call_context import (  # noqa: E402
    get_tool_call_id,
    reset_tool_call_id,
    set_tool_call_id,
)
from utils.tool_call_id import extract_stream_tool_call_id  # noqa: E402


def test_extract_stream_tool_call_id_from_tool_message():
    output = SimpleNamespace(tool_call_id="call_from_msg")
    event = {"data": {"output": output}, "metadata": {}}
    assert extract_stream_tool_call_id(event) == "call_from_msg"


def test_extract_stream_tool_call_id_from_metadata():
    event = {
        "metadata": {"langgraph_tool_call_id": "call_meta"},
        "data": {},
    }
    assert extract_stream_tool_call_id(event) == "call_meta"


def test_extract_stream_tool_call_id_from_contextvar():
    token = set_tool_call_id("call_ctx")
    try:
        assert get_tool_call_id() == "call_ctx"
        assert extract_stream_tool_call_id({"data": {}, "metadata": {}}) == "call_ctx"
    finally:
        reset_tool_call_id(token)


def test_interceptor_injects_x_tool_call_id():
    token = set_tool_call_id("call_hdr")
    captured = {}

    async def handler(request):
        captured["headers"] = dict(request.headers or {})
        return "ok"

    async def run():
        interceptor = ForwardRequestHeadersInterceptor()
        request = SimpleNamespace(
            name="demo",
            args={},
            server_name="api-server",
            headers=None,
            runtime=None,
            override=lambda **kw: SimpleNamespace(
                name="demo",
                args={},
                server_name="api-server",
                headers=kw.get("headers"),
                runtime=None,
            ),
        )
        # MCPToolCallRequest.override is a method — use a real dataclass-like stand-in
        from langchain_mcp_adapters.interceptors import MCPToolCallRequest

        req = MCPToolCallRequest(
            name="demo",
            args={},
            server_name="api-server",
            headers=None,
            runtime=None,
        )
        result = await interceptor(req, handler)
        assert result == "ok"
        assert captured["headers"]["x-tool-call-id"] == "call_hdr"

    try:
        asyncio.run(run())
    finally:
        reset_tool_call_id(token)


if __name__ == "__main__":
    test_extract_stream_tool_call_id_from_tool_message()
    test_extract_stream_tool_call_id_from_metadata()
    test_extract_stream_tool_call_id_from_contextvar()
    test_interceptor_injects_x_tool_call_id()
    print("tool_call_id tests passed")
