"""Tests for create scope resolution via createdResource only."""
from __future__ import annotations

import json

from services.scope_hooks import handle_tool_end
from utils.execution_scope import execution_scope_run, get_scope_info
from utils.scope_resolver import resolve_scope_after_create

APP_GUID = "8ec70444-7f7b-f111-8310-0050569978c0"
PAGE_GUID = "903e9842-727b-f111-8310-0050569978c0"
PRODUCT_GUID = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
API_GUID = "b2c3d4e5-f6a7-8901-bcde-f12345678901"
MICROSERVICE_GUID = "c3d4e5f6-a7b8-9012-cdef-123456789012"
APPLICATION_SERVICE_GUID = "a7b8c9d0-e1f2-3456-0123-567890123456"
ENTRY_PRODUCT = "d81af348-ed6a-f111-830e-0050569978c0"


def _ok_envelope(resource_type: str, data_guid: str) -> dict:
    return {
        "success": True,
        "data": {"data": data_guid},
        "createdResource": {"type": resource_type, "id": data_guid},
    }


class _ToolMessage:
    """Minimal LangChain ToolMessage shape from on_tool_end."""

    def __init__(self, text: str, *, name: str = "create_app"):
        self.content = [{"type": "text", "text": text, "id": "lc_test"}]
        self.name = name


def test_create_app_updates_scope_from_envelope():
    with execution_scope_run(
        {"resource-type": "product", "resource-ref-id": ENTRY_PRODUCT},
    ):
        handle_tool_end("create_app", json.dumps(_ok_envelope("app", APP_GUID)))
        info = get_scope_info()
        assert info["current"]["resource_type"] == "app"
        assert info["current"]["resource_ref_id"] == APP_GUID


def test_without_created_resource_does_not_update_scope():
    """No tool-name/path map — envelope required."""
    body = {"success": True, "data": {"data": APP_GUID}}
    assert resolve_scope_after_create("create_app", body) is None
    with execution_scope_run(
        {"resource-type": "product", "resource-ref-id": ENTRY_PRODUCT},
    ):
        handle_tool_end("create_app", json.dumps(body))
        info = get_scope_info()
        assert info["current"]["resource_type"] == "product"


def test_create_page_updates_scope():
    with execution_scope_run(
        {"resource-type": "app", "resource-ref-id": APP_GUID},
    ):
        handle_tool_end("create_page", json.dumps(_ok_envelope("page", PAGE_GUID)))
        info = get_scope_info()
        assert info["current"]["resource_type"] == "page"
        assert info["current"]["resource_ref_id"] == PAGE_GUID


def test_failed_create_does_not_update_scope():
    with execution_scope_run(
        {"resource-type": "product", "resource-ref-id": ENTRY_PRODUCT},
    ):
        handle_tool_end(
            "create_app",
            json.dumps({"success": False, "error": "Unauthorized"}),
        )
        info = get_scope_info()
        assert info["current"]["resource_type"] == "product"


def test_create_api_scope_envelope():
    resolved = resolve_scope_after_create("create_api", _ok_envelope("api", API_GUID))
    assert resolved == ("api", API_GUID, "after:create_api")


def test_create_product_scope():
    resolved = resolve_scope_after_create(
        "create_product", _ok_envelope("product", PRODUCT_GUID)
    )
    assert resolved == ("product", PRODUCT_GUID, "after:create_product")


def test_microservice_create_scope():
    resolved = resolve_scope_after_create(
        "microservice_create",
        _ok_envelope("microservice", MICROSERVICE_GUID),
    )
    assert resolved == ("microservice", MICROSERVICE_GUID, "after:microservice_create")


def test_create_application_service_scope():
    resolved = resolve_scope_after_create(
        "create_custom_application_service",
        _ok_envelope("application_service", APPLICATION_SERVICE_GUID),
    )
    assert resolved == (
        "application_service",
        APPLICATION_SERVICE_GUID,
        "after:create_custom_application_service",
    )


def test_list_with_envelope_still_updates():
    """Any tool name that returns createdResource can update scope (safety net)."""
    resolved = resolve_scope_after_create(
        "list_apps", _ok_envelope("app", APP_GUID)
    )
    assert resolved == ("app", APP_GUID, "after:list_apps")


def test_create_app_scope_from_langchain_tool_message():
    output = _ToolMessage(json.dumps(_ok_envelope("app", APP_GUID)))
    resolved = resolve_scope_after_create("create_app", output)
    assert resolved == ("app", APP_GUID, "after:create_app")


def test_failed_create_with_guid_body_does_not_update_scope():
    payload = {
        "success": False,
        "error": "Unauthorized",
        "data": {"data": APP_GUID},
        "createdResource": {"type": "app", "id": APP_GUID},
    }
    with execution_scope_run(
        {"resource-type": "product", "resource-ref-id": ENTRY_PRODUCT},
    ):
        handle_tool_end("create_app", json.dumps(payload))
        info = get_scope_info()
        assert info["current"]["resource_type"] == "product"
        assert info["current"]["resource_ref_id"] == ENTRY_PRODUCT
        assert resolve_scope_after_create("create_app", payload) is None


def test_agent_set_after_platform_create_is_idempotent():
    from agent.scope_tools import set_resource_scope

    with execution_scope_run(
        {"resource-type": "product", "resource-ref-id": ENTRY_PRODUCT},
    ):
        handle_tool_end("create_app", json.dumps(_ok_envelope("app", APP_GUID)))
        raw = set_resource_scope.invoke(
            {"resource_type": "app", "resource_ref_id": APP_GUID}
        )
        result = json.loads(raw)
        assert result["success"] is True
        assert result["current"]["resource_type"] == "app"
        assert result["current"]["resource_ref_id"] == APP_GUID
        info = get_scope_info()
        assert info["current"]["resource_ref_id"] == APP_GUID
