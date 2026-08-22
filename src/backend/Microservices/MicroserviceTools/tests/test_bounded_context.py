from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock


TOOLS_ROOT = Path(__file__).resolve().parents[1]


class _FastMCP:
    def __init__(self, *_args, **_kwargs):
        pass

    def tool(self):
        return lambda function: function


def _load_module():
    mcp_module = types.ModuleType("mcp")
    mcp_server_module = types.ModuleType("mcp.server")
    fastmcp_module = types.ModuleType("mcp.server.fastmcp")
    fastmcp_module.FastMCP = _FastMCP

    settings_module = types.ModuleType("settings")
    settings_module.BOUNDED_CONTEXT_MCP_DISPLAY_NAME = "bounded-context-server"
    settings_module.HOST = "127.0.0.1"
    settings_module.PORT = 8084

    core_module = types.ModuleType("core")
    payloads_module = types.ModuleType("core.payloads")
    payloads_module.omit_none = lambda **fields: {
        key: value for key, value in fields.items() if value is not None
    }
    upstream_module = types.ModuleType("core.upstream")
    upstream_module.call_upstream = AsyncMock()

    injected = {
        "mcp": mcp_module,
        "mcp.server": mcp_server_module,
        "mcp.server.fastmcp": fastmcp_module,
        "settings": settings_module,
        "core": core_module,
        "core.payloads": payloads_module,
        "core.upstream": upstream_module,
    }
    previous = {name: sys.modules.get(name) for name in injected}
    sys.modules.update(injected)
    try:
        path = TOOLS_ROOT / "servers" / "bounded_context.py"
        spec = importlib.util.spec_from_file_location("bounded_context_under_test", path)
        module = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(module)
        return module
    finally:
        for name, old_module in previous.items():
            if old_module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old_module


class BoundedContextToolsTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.module = _load_module()
        self.call = AsyncMock()
        self.module._call_upstream = self.call

    async def test_list_uses_scoped_list_without_user_inputs(self):
        self.call.return_value = {"success": True, "data": {"data": []}}

        await self.module.list_bounded_contexts()

        self.call.assert_awaited_once_with(
            tool_name="boundedContext_list",
            payload={},
        )

    async def test_list_uses_dropdown_for_contextual_microservice_id(self):
        self.call.return_value = {"success": True, "data": {"data": []}}

        await self.module.list_bounded_contexts(microserviceId="microservice-guid")

        self.call.assert_awaited_once_with(
            tool_name="boundedContext_dropdownlist",
            payload={"microserviceId": "microservice-guid"},
        )

    async def test_create_sends_only_supplied_fields(self):
        self.call.return_value = {"success": True, "data": {"data": "new-guid"}}

        await self.module.create_bounded_context(
            name="فروش",
            englishName="Sales",
            microserviceId="microservice-guid",
            acronym="SAL",
        )

        self.call.assert_awaited_once_with(
            tool_name="boundedContext_create",
            payload={
                "name": "فروش",
                "englishName": "Sales",
                "microserviceId": "microservice-guid",
                "acronym": "SAL",
            },
        )

    async def test_update_gets_and_merges_omitted_fields(self):
        self.call.side_effect = [
            {
                "success": True,
                "data": {
                    "data": {
                        "guid": "context-guid",
                        "name": "فروش",
                        "englishName": "Sales",
                        "acronym": "SAL",
                        "description": "Current description",
                    }
                },
            },
            {"success": True, "data": {"data": True}},
        ]

        await self.module.update_bounded_context(
            guid="context-guid",
            name="مدیریت فروش",
        )

        self.assertEqual(
            self.call.await_args_list[0].kwargs,
            {"tool_name": "boundedContext_get", "payload": {"guid": "context-guid"}},
        )
        self.assertEqual(
            self.call.await_args_list[1].kwargs,
            {
                "tool_name": "boundedContext_update",
                "payload": {
                    "guid": "context-guid",
                    "name": "مدیریت فروش",
                    "englishName": "Sales",
                    "acronym": "SAL",
                    "description": "Current description",
                },
            },
        )

    async def test_update_rejects_empty_change(self):
        result = await self.module.update_bounded_context(guid="context-guid")

        self.assertFalse(result["success"])
        self.call.assert_not_awaited()

    async def test_delete_uses_web_api_graphql_name(self):
        self.call.return_value = {"success": True, "data": {"data": True}}

        await self.module.delete_bounded_context(guid="context-guid")

        self.call.assert_awaited_once_with(
            tool_name="boundedContext_delete",
            payload={"guid": "context-guid"},
        )


if __name__ == "__main__":
    unittest.main()
