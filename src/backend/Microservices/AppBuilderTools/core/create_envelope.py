"""Attach stable create identity for AiEngine scope (Tools-side only).

Each create tool must pass explicit type + id from its own upstream schema —
no automatic guid discovery.
"""
from __future__ import annotations

import re
from typing import Any

GUID_RE = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
)
_NULL_GUID = "00000000-0000-0000-0000-000000000000"


def _is_guid(value: str) -> bool:
    guid = value.strip()
    if not GUID_RE.fullmatch(guid):
        return False
    return guid.lower() != _NULL_GUID


def create_guid_from_upstream_data(response: dict[str, Any]) -> str | None:
    """Common Studio create shape: ``data`` is str GUID or ``data.data`` is GUID.

    Tools that know this is their schema may use this; prefer tool-local parse
    when the shape differs.
    """
    if not isinstance(response, dict) or response.get("success") is False:
        return None
    data = response.get("data")
    if isinstance(data, str) and _is_guid(data):
        return data.strip()
    if isinstance(data, dict):
        inner = data.get("data")
        if isinstance(inner, str) and _is_guid(inner):
            return inner.strip()
        for key in ("guid", "id"):
            val = data.get(key)
            if isinstance(val, str) and _is_guid(val):
                return val.strip()
    return None


def with_created_resource(
    response: dict[str, Any],
    resource_type: str,
    resource_id: str,
) -> dict[str, Any]:
    """Return *response* with ``createdResource`` when both type and id are valid.

    Call from create tools after a successful upstream call, with the new resource
    identity taken from that tool's known response schema.
    """
    if not isinstance(response, dict) or response.get("success") is False:
        return response
    rtype = (resource_type or "").strip()
    rid = (resource_id or "").strip()
    if not rtype or not _is_guid(rid):
        return response
    out = dict(response)
    out["createdResource"] = {"type": rtype, "id": rid}
    return out
