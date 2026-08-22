"""Upstream fetch helpers for dynamic knowledge graph sync."""
from __future__ import annotations

import json
from typing import Any

from core.upstream import call_upstream, unwrap_upstream_list, unwrap_upstream_record


async def fetch_component(component_id: str) -> dict[str, Any]:
    result = await call_upstream(
        "componentOfApp_get",
        {"resourceType": "NORMAL", "resourceGuid": component_id},
    )
    if not result.get("success"):
        raise RuntimeError(result.get("error") or "resolve_component failed")
    return unwrap_upstream_record(result)


async def fetch_elements(component_id: str) -> list[dict[str, Any]]:
    result = await call_upstream(
        "componentElement_list",
        {"componentId": component_id},
    )
    if not result.get("success"):
        raise RuntimeError(result.get("error") or "get_component_element_list failed")
    return unwrap_upstream_list(result)


async def fetch_states(component_id: str) -> list[dict[str, Any]]:
    result = await call_upstream(
        "componentState_list",
        {"componentId": component_id},
    )
    if not result.get("success"):
        raise RuntimeError(result.get("error") or "get_component_state_list failed")
    return unwrap_upstream_list(result)


async def fetch_properties(component_id: str) -> list[dict[str, Any]]:
    result = await call_upstream(
        "componentProperty_list",
        {"componentId": component_id},
    )
    if not result.get("success"):
        raise RuntimeError(result.get("error") or "get_component_property_list failed")
    return unwrap_upstream_list(result)


async def fetch_element_events(element_guid: str, component_id: str) -> list[dict[str, Any]]:
    result = await call_upstream(
        "componentEvent_list",
        {
            "componentId": component_id,
            "componentElementId": element_guid,
        },
    )
    if not result.get("success"):
        return []
    return unwrap_upstream_list(result)


async def fetch_pages() -> list[dict[str, Any]]:
    result = await call_upstream("page_list", {})
    if not result.get("success"):
        raise RuntimeError(result.get("error") or "get_page_list failed")
    return unwrap_upstream_list(result)


async def fetch_layouts() -> list[dict[str, Any]]:
    result = await call_upstream("layout_list", {})
    if not result.get("success"):
        raise RuntimeError(result.get("error") or "get_layout_list failed")
    return unwrap_upstream_list(result)


async def fetch_components() -> list[dict[str, Any]]:
    result = await call_upstream("componentOfApp_list", {})
    if not result.get("success"):
        raise RuntimeError(result.get("error") or "get_component_list failed")
    return unwrap_upstream_list(result)


def parse_element_text(raw_item: dict[str, Any]) -> dict[str, Any]:
    text = raw_item.get("elementText")
    if isinstance(text, str):
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {}
    if isinstance(text, dict):
        return text
    return {}
