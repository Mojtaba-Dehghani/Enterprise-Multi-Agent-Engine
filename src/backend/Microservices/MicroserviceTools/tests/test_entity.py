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
        self.tools = {}

    def tool(self):
        def register(function):
            self.tools[function.__name__] = function
            return function

        return register


def _load_module():
    mcp_module = types.ModuleType("mcp")
    mcp_server_module = types.ModuleType("mcp.server")
    fastmcp_module = types.ModuleType("mcp.server.fastmcp")
    fastmcp_module.FastMCP = _FastMCP

    settings_module = types.ModuleType("settings")
    settings_module.ENTITY_MCP_DISPLAY_NAME = "entity-server"
    settings_module.HOST = "127.0.0.1"
    settings_module.PORT = 8084

    core_module = types.ModuleType("core")
    payloads_module = types.ModuleType("core.payloads")
    payloads_module.omit_none = lambda **fields: {
        key: value for key, value in fields.items() if value is not None
    }
    payloads_module.list_query_payload = payloads_module.omit_none

    request_headers_module = types.ModuleType("core.request_headers")
    request_headers_module.headers = {}
    request_headers_module.incoming_header = (
        lambda name: request_headers_module.headers.get(name)
    )

    upstream_module = types.ModuleType("core.upstream")
    upstream_module.call_upstream = AsyncMock()

    injected = {
        "mcp": mcp_module,
        "mcp.server": mcp_server_module,
        "mcp.server.fastmcp": fastmcp_module,
        "settings": settings_module,
        "core": core_module,
        "core.payloads": payloads_module,
        "core.request_headers": request_headers_module,
        "core.upstream": upstream_module,
    }
    previous = {name: sys.modules.get(name) for name in injected}
    feature_names = [
        name
        for name in tuple(sys.modules)
        if name == "features" or name.startswith("features.entity")
    ]
    previous_features = {name: sys.modules.pop(name) for name in feature_names}
    tools_path = str(TOOLS_ROOT)
    path_was_present = tools_path in sys.path
    if not path_was_present:
        sys.path.insert(0, tools_path)
    sys.modules.update(injected)
    try:
        path = TOOLS_ROOT / "servers" / "entity.py"
        spec = importlib.util.spec_from_file_location("entity_under_test", path)
        module = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(module)
        module._test_headers = request_headers_module.headers
        module._test_call = upstream_module.call_upstream
        return module
    finally:
        for name in tuple(sys.modules):
            if name == "features" or name.startswith("features.entity"):
                sys.modules.pop(name, None)
        sys.modules.update(previous_features)
        for name, old_module in previous.items():
            if old_module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old_module
        if not path_was_present:
            sys.path.remove(tools_path)


class EntityToolsTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.module = _load_module()
        self.call = self.module._test_call

    async def test_composition_root_registers_all_tools(self):
        self.assertEqual(
            set(self.module.mcp.tools),
            {
                "list_entities",
                "get_entity",
                "create_entity",
                "update_entity",
                "delete_entity",
                "list_entity_properties",
                "get_entity_property",
                "create_entity_property",
                "update_entity_property",
                "delete_entity_property",
                "list_entity_property_limitations",
                "list_available_entity_property_limitations",
                "get_entity_property_limitation",
                "create_entity_property_limitation",
                "update_entity_property_limitation",
                "delete_entity_property_limitation",
            },
        )

    async def test_entity_tools_use_web_api_graphql_names(self):
        self.call.return_value = {"success": True, "data": {"data": []}}

        await self.module.list_entities(name="مشتری")
        await self.module.get_entity(guid="entity-guid")
        await self.module.delete_entity(guid="entity-guid")

        self.assertEqual(
            [item.kwargs["tool_name"] for item in self.call.await_args_list],
            ["entity_list", "entity_get", "entity_delete"],
        )

    async def test_create_entity_sends_only_minimum_business_fields(self):
        self.call.return_value = {"success": True, "data": {"data": "new-guid"}}

        await self.module.create_entity(name="مشتری", englishName="Customer")

        self.call.assert_awaited_once_with(
            tool_name="entity_create",
            payload={
                "name": "مشتری",
                "englishName": "Customer",
                "entityKind": "STANDARD",
            },
        )

    async def test_update_entity_reads_and_preserves_omitted_fields(self):
        self.call.side_effect = [
            {
                "success": True,
                "data": {
                    "data": {
                        "name": "مشتری",
                        "englishName": "Customer",
                        "tableName": "CUS",
                        "description": "old",
                        "iconName": "person",
                        "entityKind": "STANDARD",
                        "haveHistoryLog": "NOT_HAVE",
                        "haveOperationLog": "NO_LOG",
                        "acronym": "CUS",
                    }
                },
            },
            {"success": True, "data": {"data": True}},
        ]

        await self.module.update_entity(
            guid="entity-guid",
            description="new",
        )

        self.assertEqual(
            self.call.await_args_list[0].kwargs,
            {"tool_name": "entity_get", "payload": {"guid": "entity-guid"}},
        )
        self.assertEqual(
            self.call.await_args_list[1].kwargs,
            {
                "tool_name": "entity_update",
                "payload": {
                    "guid": "entity-guid",
                    "name": "مشتری",
                    "englishName": "Customer",
                    "tableName": "CUS",
                    "description": "new",
                    "iconName": "person",
                    "entityKind": "STANDARD",
                    "haveHistoryLog": "NOT_HAVE",
                    "haveOperationLog": "NO_LOG",
                    "acronym": "CUS",
                },
            },
        )

    async def test_create_property_uses_entity_scope_and_defaults(self):
        self.module._test_headers.update(
            {"resource-type": "entity", "resource-ref-id": "entity-guid"}
        )
        self.call.return_value = {
            "success": True,
            "data": {"data": "property-guid"},
        }

        await self.module.create_entity_property(
            name="کد ملی",
            englishName="NationalCode",
            required=True,
        )

        self.call.assert_awaited_once_with(
            tool_name="entityValueObjectProperty_create",
            payload={
                "parentEntityId": "entity-guid",
                "name": "کد ملی",
                "englishName": "NationalCode",
                "propertyType": "STANDARD",
                "standardType": "STRING",
                "nullablity": "NOT_NULL",
            },
        )

    async def test_property_read_and_delete_use_graphql_names(self):
        self.module._test_headers.update(
            {"resource-type": "entity", "resource-ref-id": "entity-guid"}
        )
        self.call.return_value = {"success": True, "data": {"data": []}}

        await self.module.list_entity_properties()
        await self.module.get_entity_property(guid="property-guid")
        await self.module.delete_entity_property(guid="property-guid")

        self.assertEqual(
            [item.kwargs for item in self.call.await_args_list],
            [
                {
                    "tool_name": "entityValueObjectProperty_list",
                    "payload": {
                        "entityId": "entity-guid",
                        "propertyType": "STANDARD",
                    },
                },
                {
                    "tool_name": "entityValueObjectProperty_get",
                    "payload": {
                        "guid": "property-guid",
                        "propertyType": "STANDARD",
                    },
                },
                {
                    "tool_name": "entityValueObjectProperty_delete",
                    "payload": {
                        "guid": "property-guid",
                        "propertyType": "STANDARD",
                        "deleteWithDependency": False,
                    },
                },
            ],
        )

    async def test_update_property_reads_and_merges_required_fields(self):
        self.call.side_effect = [
            {
                "success": True,
                "data": {
                    "data": {
                        "name": "کد ملی",
                        "englishName": "NationalCode",
                        "standardType": "STRING",
                        "description": "old",
                        "nullablity": "NOT_NULL",
                        "acronym": "NAT",
                    }
                },
            },
            {"success": True, "data": {"data": True}},
        ]

        await self.module.update_entity_property(
            guid="property-guid",
            description="new",
        )

        self.assertEqual(
            self.call.await_args_list[1].kwargs,
            {
                "tool_name": "entityValueObjectProperty_update",
                "payload": {
                    "guid": "property-guid",
                    "name": "کد ملی",
                    "englishName": "NationalCode",
                    "propertyType": "STANDARD",
                    "standardType": "STRING",
                    "description": "new",
                    "nullablity": "NOT_NULL",
                    "acronym": "NAT",
                },
            },
        )

    async def test_limitation_tools_use_graphql_names_and_safe_delete(self):
        self.call.return_value = {"success": True, "data": {"data": []}}

        await self.module.list_entity_property_limitations(
            entityPropertyId="property-guid"
        )
        await self.module.list_available_entity_property_limitations(
            entityPropertyId="property-guid"
        )
        await self.module.get_entity_property_limitation(guid="limitation-guid")
        await self.module.delete_entity_property_limitation(guid="limitation-guid")

        self.assertEqual(
            [item.kwargs for item in self.call.await_args_list],
            [
                {
                    "tool_name": "entityValueObjectPropertyLimitation_list",
                    "payload": {"propertyStandardId": "property-guid"},
                },
                {
                    "tool_name": (
                        "entityValueObjectPropertyLimitation_dropdownlist"
                    ),
                    "payload": {"propertyStandardId": "property-guid"},
                },
                {
                    "tool_name": "entityValueObjectPropertyLimitation_get",
                    "payload": {"guid": "limitation-guid"},
                },
                {
                    "tool_name": "entityValueObjectPropertyLimitation_delete",
                    "payload": {
                        "guid": "limitation-guid",
                        "deleteWithStandardType": False,
                    },
                },
            ],
        )

    async def test_create_limitation_sends_only_semantic_values(self):
        self.call.side_effect = [
            {
                "success": True,
                "data": {"data": [{"id": "NATIONAL_CODE"}]},
            },
            {
                "success": True,
                "data": {"data": "limitation-guid"},
            },
        ]

        await self.module.create_entity_property_limitation(
            limitationType="NATIONAL_CODE",
            entityPropertyId="property-guid",
        )

        self.assertEqual(
            [item.kwargs for item in self.call.await_args_list],
            [
                {
                    "tool_name": (
                        "entityValueObjectPropertyLimitation_dropdownlist"
                    ),
                    "payload": {"propertyStandardId": "property-guid"},
                },
                {
                    "tool_name": "entityValueObjectPropertyLimitation_create",
                    "payload": {
                        "entityPropertyId": "property-guid",
                        "limitationType": "NATIONAL_CODE",
                    },
                },
            ],
        )

    async def test_create_limitation_rejects_not_null_when_not_available(self):
        self.call.return_value = {
            "success": True,
            "data": {"data": [{"id": "NOT_EMPTY"}]},
        }

        result = await self.module.create_entity_property_limitation(
            limitationType="NOT_NULL",
            entityPropertyId="property-guid",
        )

        self.assertFalse(result["success"])
        self.assertIn("required=True", result["error"])
        self.call.assert_awaited_once_with(
            tool_name="entityValueObjectPropertyLimitation_dropdownlist",
            payload={"propertyStandardId": "property-guid"},
        )

    async def test_limitation_rejects_missing_required_operands(self):
        result = await self.module.create_entity_property_limitation(
            limitationType="RANGE",
            entityPropertyId="property-guid",
            limitationOperandFirst="1",
        )

        self.assertFalse(result["success"])
        self.call.assert_not_awaited()

    async def test_update_limitation_reads_and_preserves_required_values(self):
        self.call.side_effect = [
            {
                "success": True,
                "data": {
                    "data": {
                        "limitationType": "STRING_SIZE_WITH_RANGE",
                        "limitationOperandFirst": "2",
                        "limitationOperandSecond": "50",
                        "description": "old",
                    }
                },
            },
            {"success": True, "data": {"data": True}},
        ]

        await self.module.update_entity_property_limitation(
            guid="limitation-guid",
            entityPropertyId="property-guid",
            limitationOperandSecond="80",
        )

        self.assertEqual(
            self.call.await_args_list[1].kwargs,
            {
                "tool_name": "entityValueObjectPropertyLimitation_update",
                "payload": {
                    "guid": "limitation-guid",
                    "entityPropertyId": "property-guid",
                    "limitationType": "STRING_SIZE_WITH_RANGE",
                    "limitationOperandFirst": "2",
                    "limitationOperandSecond": "80",
                    "description": "old",
                },
            },
        )


if __name__ == "__main__":
    unittest.main()
