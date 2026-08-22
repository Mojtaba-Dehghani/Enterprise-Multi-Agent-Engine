"""Tests for execution scope."""
from __future__ import annotations

from utils.execution_scope import execution_scope_run, get_scope_info, set_scope


def test_init_from_request_headers():
    with execution_scope_run({"resource-type": "component", "resource-ref-id": "comp-1"}):
        info = get_scope_info()
        assert info["current"]["resource_type"] == "component"
        assert info["current"]["resource_ref_id"] == "comp-1"
        assert info["entry"]["resource_type"] == "component"


def test_set_scope_updates_current():
    with execution_scope_run({"resource-type": "product", "resource-ref-id": "product-42"}):
        result = set_scope("app", "app-100")
        assert result["success"] is True
        assert result["current"]["resource_type"] == "app"
        assert result["entry"]["resource_type"] == "product"
