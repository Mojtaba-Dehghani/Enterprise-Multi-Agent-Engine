from __future__ import annotations

import importlib
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock


TOOLS_ROOT = Path(__file__).resolve().parents[1]


def _load_modules():
    request_headers = types.ModuleType("core.request_headers")
    request_headers.incoming_header = lambda _name: None
    upstream = types.ModuleType("core.upstream")
    upstream.call_upstream = AsyncMock()

    injected = {
        "core.request_headers": request_headers,
        "core.upstream": upstream,
    }
    previous = {name: sys.modules.get(name) for name in injected}
    previous_features = {
        name: module
        for name, module in tuple(sys.modules.items())
        if name == "features" or name.startswith("features.application_service")
    }
    for name in previous_features:
        sys.modules.pop(name, None)

    tools_path = str(TOOLS_ROOT)
    path_was_present = tools_path in sys.path
    if not path_was_present:
        sys.path.insert(0, tools_path)
    sys.modules.update(injected)
    try:
        registry = importlib.import_module("features.application_service.element_registry")
        graph = importlib.import_module("features.application_service.graph")
        graph.call_upstream = upstream.call_upstream
        return registry, graph, upstream.call_upstream
    finally:
        for name in tuple(sys.modules):
            if name == "features" or name.startswith("features.application_service"):
                sys.modules.pop(name, None)
        sys.modules.update(previous_features)
        for name, old_module in previous.items():
            if old_module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old_module
        if not path_was_present:
            sys.path.remove(tools_path)


class ApplicationServiceElementRegistryTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.registry, self.graph, self.call = _load_modules()

    async def test_rest_connector_resolves_without_upstream_catalog_call(self):
        result = await self.registry.get_application_service_element_type(
            "REST_CONNECTOR"
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["data"]["upstreamElementType"], "Connector")
        self.assertEqual(
            result["data"]["connectorDefinitionId"],
            "7b8c9d0e-1f2a-3b4c-5d6e-7f8a9b0c1d2e",
        )
        self.call.assert_not_awaited()

    async def test_registry_search_returns_canonical_logical_type_locally(self):
        result = await self.registry.list_application_service_element_types(
            query="http rest"
        )

        self.assertTrue(result["success"])
        self.assertEqual(
            [item["elementType"] for item in result["data"]],
            ["REST_CONNECTOR"],
        )
        self.call.assert_not_awaited()

    async def test_existing_system_service_alias_is_preserved(self):
        local_registry, error = await self.registry.load_element_registry()

        self.assertIsNone(error)
        descriptor = local_registry.resolve("SystemApplicationservice")
        self.assertEqual(descriptor.element_type, "SYSTEM_APPLICATION_SERVICE")
        self.assertEqual(
            descriptor.creation_tool,
            "add_system_application_service_call",
        )

    async def test_create_rest_connector_uses_registry_defaults_and_definition(self):
        self.call.side_effect = [
            {"success": True, "data": {"data": {"nodes": []}}},
            {"success": True, "data": {"data": "element-guid"}},
            {"success": True, "data": {"data": {"nodes": []}}},
        ]

        result = await self.graph.create_application_service_element(
            "REST_CONNECTOR",
            applicationServiceId="service-guid",
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["data"]["elementId"], "element-guid")
        self.assertEqual(
            self.call.await_args_list[1].kwargs,
            {
                "tool_name": "applicationServiceElement_create",
                "payload": {
                    "ownerApplicationServiceId": "service-guid",
                    "codeFlowElementTypeId": "c5a1b2c3-d4e5-f6a7-b8c9-d0e1f2a3b4c5",
                    "order": 0,
                    "status": "ACTIVE",
                    "codeFlowElementVersion": 1,
                    "connectorDefinitionId": "7b8c9d0e-1f2a-3b4c-5d6e-7f8a9b0c1d2e",
                    "name": "RestConnector",
                },
            },
        )

    async def test_connector_variant_is_part_of_idempotent_identity(self):
        graph_with_rest = {
            "success": True,
            "data": {
                "data": {
                    "nodes": [
                        {
                            "guid": "rest-guid",
                            "codeFlowElementTypeId": (
                                "c5a1b2c3-d4e5-f6a7-b8c9-d0e1f2a3b4c5"
                            ),
                            "metadata": {
                                "connectorDefinitionId": (
                                    "7b8c9d0e-1f2a-3b4c-5d6e-7f8a9b0c1d2e"
                                )
                            },
                            "name": "ExternalCall",
                        }
                    ]
                }
            },
        }
        self.call.side_effect = [
            graph_with_rest,
            {"success": True, "data": {"data": "sql-guid"}},
            graph_with_rest,
        ]

        result = await self.graph.create_application_service_element(
            "SQL_CONNECTOR",
            applicationServiceId="service-guid",
            name="ExternalCall",
        )

        self.assertTrue(result["success"])
        self.assertEqual(
            self.call.await_args_list[1].kwargs["payload"]["connectorDefinitionId"],
            "e9f1d8c7-5a4b-4d3e-9c2f-1b8a7e6d5c4a",
        )

    async def test_same_connector_variant_resumes_from_real_graph_metadata(self):
        graph_with_rest = {
            "success": True,
            "data": {
                "data": {
                    "nodes": [
                        {
                            "id": "rest-guid",
                            "elementType": "CONNECTOR",
                            "metadata": {
                                "connectorDefinitionId": (
                                    "7b8c9d0e-1f2a-3b4c-5d6e-7f8a9b0c1d2e"
                                )
                            },
                            "name": "RestConnector",
                        }
                    ]
                }
            },
        }
        self.call.side_effect = [graph_with_rest, graph_with_rest]

        result = await self.graph.create_application_service_element(
            "REST_CONNECTOR",
            applicationServiceId="service-guid",
        )

        self.assertTrue(result["success"])
        self.assertTrue(result["data"]["resumed"])
        self.assertEqual(result["data"]["elementId"], "rest-guid")
        self.assertEqual(
            [item.kwargs["tool_name"] for item in self.call.await_args_list],
            ["codeFlowGraph_get", "codeFlowGraph_get"],
        )

    async def test_backend_managed_child_is_rejected_without_upstream_calls(self):
        result = await self.graph.create_application_service_element(
            "IF_VERSION1",
            applicationServiceId="service-guid",
        )

        self.assertFalse(result["success"])
        self.assertIn("MANAGED", result["error"])
        self.call.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
