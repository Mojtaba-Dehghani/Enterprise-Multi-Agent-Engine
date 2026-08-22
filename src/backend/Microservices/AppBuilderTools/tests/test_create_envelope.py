"""Tests for Tools create_envelope helper."""
from __future__ import annotations

from core.create_envelope import (
    create_guid_from_upstream_data,
    with_created_resource,
)

GUID = "8ec70444-7f7b-f111-8310-0050569978c0"


def test_with_created_resource_requires_explicit_id():
    body = {"success": True, "data": {"data": GUID}}
    out = with_created_resource(body, "app", GUID)
    assert out["createdResource"] == {"type": "app", "id": GUID}


def test_with_created_resource_skips_missing_id():
    body = {"success": True, "data": {"data": GUID}}
    out = with_created_resource(body, "app", "")
    assert "createdResource" not in out


def test_with_created_resource_skips_failure():
    body = {"success": False, "error": "nope", "data": {"data": GUID}}
    out = with_created_resource(body, "app", GUID)
    assert "createdResource" not in out


def test_create_guid_from_upstream_data():
    assert create_guid_from_upstream_data({"success": True, "data": {"data": GUID}}) == GUID
    assert create_guid_from_upstream_data({"success": False, "data": {"data": GUID}}) is None
