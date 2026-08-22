"""Unit tests for tool error middleware helpers."""
from __future__ import annotations

import json

from langchain_core.messages import ToolMessage

from agent.tool_error_middleware import (
    _tool_response_fields,
    is_tool_failure,
)


def test_is_tool_failure_detects_success_false():
    content = json.dumps({"success": False, "error": "Name is required"})
    assert is_tool_failure(content) is True


def test_is_tool_failure_detects_error_status():
    assert is_tool_failure("ok", status="error") is True


def test_tool_response_fields_ignores_command_like_results():
    class Command:
        update = {"messages": []}

    assert _tool_response_fields(Command()) is None


def test_tool_response_fields_reads_tool_message():
    msg = ToolMessage(content='{"success": true}', tool_call_id="call_1")
    assert _tool_response_fields(msg) == ('{"success": true}', None, "call_1", None)
