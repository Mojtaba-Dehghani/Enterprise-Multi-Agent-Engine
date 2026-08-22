"""Tests for agent set_resource_scope validation (type + GUID only)."""
from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from agent.scope_tools import set_resource_scope
from utils.execution_scope import execution_scope_run, get_scope_info

APP_GUID = "8ec70444-7f7b-f111-8310-0050569978c0"
PRODUCT_GUID = "d81af348-ed6a-f111-830e-0050569978c0"
NULL_GUID = "00000000-0000-0000-0000-000000000000"


def _invoke(resource_type: str, resource_ref_id: str) -> dict:
    raw = set_resource_scope.invoke(
        {"resource_type": resource_type, "resource_ref_id": resource_ref_id}
    )
    return json.loads(raw)


def test_set_resource_scope_valid_type_and_guid():
    with execution_scope_run(
        {"resource-type": "product", "resource-ref-id": PRODUCT_GUID},
    ):
        result = _invoke("app", APP_GUID)
        assert result["success"] is True
        assert result["current"]["resource_type"] == "app"
        assert result["current"]["resource_ref_id"] == APP_GUID
        info = get_scope_info()
        assert info["current"]["resource_type"] == "app"
        assert info["entry"]["resource_type"] == "product"


def test_set_resource_scope_rejects_invalid_type():
    with execution_scope_run(
        {"resource-type": "product", "resource-ref-id": PRODUCT_GUID},
    ):
        with pytest.raises(ValidationError):
            _invoke("Application", APP_GUID)
        info = get_scope_info()
        assert info["current"]["resource_type"] == "product"
        assert info["current"]["resource_ref_id"] == PRODUCT_GUID


def test_set_resource_scope_rejects_invalid_guid():
    with execution_scope_run(
        {"resource-type": "product", "resource-ref-id": PRODUCT_GUID},
    ):
        result = _invoke("app", "not-a-guid")
        assert result["success"] is False
        info = get_scope_info()
        assert info["current"]["resource_type"] == "product"


def test_set_resource_scope_rejects_null_guid():
    with execution_scope_run(
        {"resource-type": "product", "resource-ref-id": PRODUCT_GUID},
    ):
        result = _invoke("app", NULL_GUID)
        assert result["success"] is False
        info = get_scope_info()
        assert info["current"]["resource_ref_id"] == PRODUCT_GUID
