"""Unit tests for tool-call log proxy routing helpers."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import settings  # noqa: E402
from utils.tool_call_log_routes import (  # noqa: E402
    safe_tool_call_id,
    tools_base_url,
)


def test_tools_base_url_maps_known_slugs():
    assert tools_base_url("appbuilder") == settings.MCP_BASE_URL.rstrip("/")
    assert tools_base_url("workspace") == settings.WORKSPACE_MCP_BASE_URL.rstrip("/")
    assert tools_base_url("kcs") == settings.KCS_MCP_BASE_URL.rstrip("/")
    assert tools_base_url("microservice") == settings.MICROSERVICE_MCP_BASE_URL.rstrip(
        "/"
    )
    assert tools_base_url("workdesigner") == settings.WORK_DESIGNER_MCP_BASE_URL.rstrip(
        "/"
    )
    assert tools_base_url("AppBuilder") == settings.MCP_BASE_URL.rstrip("/")


def test_tools_base_url_rejects_unknown_slug():
    assert tools_base_url("unknown") is None


def test_safe_tool_call_id_sanitizes():
    assert safe_tool_call_id("call_abc123") == "call_abc123"
    assert safe_tool_call_id("call///x") == "call_x"


def test_safe_tool_call_id_rejects_empty():
    assert safe_tool_call_id("!!!") is None
    assert safe_tool_call_id("") is None


if __name__ == "__main__":
    test_tools_base_url_maps_known_slugs()
    test_tools_base_url_rejects_unknown_slug()
    test_safe_tool_call_id_sanitizes()
    test_safe_tool_call_id_rejects_empty()
    print("tool call log proxy tests passed")
