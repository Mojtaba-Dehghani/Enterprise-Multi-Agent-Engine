"""Component event MCP — interaction handlers at component and element scope.

Mount: /event/mcp
Element tree/style tools live on element-server (/element/mcp).
Component states/properties: component-server (/component/mcp).

Three event categories (upstream `eventType` — SCREAMING_SNAKE_CASE):
  - LOAD    — component initial load (page load)
  - UPDATE  — fires when watched states / input properties / app-store props change
  - ELEMENT — user interaction on a specific element (`eventKind`: ON_CLICK, …)
"""
from __future__ import annotations

from typing import Literal

from mcp.server.fastmcp import FastMCP
import json

import settings
from core.upstream import call_upstream as _call_upstream
from core.upstream import unwrap_upstream_record

_registry_by_type: dict[str, dict] | None = None
mcp = FastMCP(
    settings.EVENT_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

ElementEventKind = Literal[
    "ON_CLICK",
    "ON_CHANGE",
    "ON_CHANGE_COMMITTED",
    "ON_BLUR",
    "ON_HOVER",
    "ON_FOCUS",
    "ON_NEXT",
    "ON_PREV",
]

EVENT_TYPE_LOAD = "LOAD"
EVENT_TYPE_UPDATE = "UPDATE"
EVENT_TYPE_ELEMENT = "ELEMENT"

# =========================================================
# --------------------- Core Helpers ----------------------
# =========================================================


def _registry_index() -> dict[str, dict]:
    global _registry_by_type
    if _registry_by_type is None:
        registry = settings.load_elements_registry()
        _registry_by_type = {
            str(entry["elementType"]): entry
            for entry in registry.get("elements", [])
            if entry.get("elementType")
        }
    return _registry_by_type


def _registry_events_for_control_type(control_type: str | None) -> dict:
    """Resolve registry `events` block from upstream controlType / elementType."""
    if not control_type:
        return {
            "elementType": None,
            "supported": False,
            "kinds": [],
        }
    canonical = str(control_type).strip()
    if not canonical:
        return {
            "elementType": None,
            "supported": False,
            "kinds": [],
        }
    by_type = _registry_index()
    entry = by_type.get(canonical)
    if not entry:
        return {
            "elementType": canonical,
            "supported": False,
            "kinds": [],
        }

    events = entry.get("events") or {}
    supported = bool(events.get("supported"))
    kinds = list(events.get("kinds") or [])
    events_from: str | None = None

    if not supported:
        impl = entry.get("implementsElementType")
        if impl and impl in by_type:
            impl_events = by_type[impl].get("events") or {}
            if impl_events.get("supported"):
                supported = True
                kinds = list(impl_events.get("kinds") or [])
                events_from = str(impl)

    return {
        "elementType": canonical,
        "implementsElementType": entry.get("implementsElementType"),
        "eventsFromType": events_from,
        "supported": supported,
        "kinds": kinds,
    }


def _validate_element_event_kind(control_type: str | None, event_kind: str) -> dict | None:
    """Return error payload when event_kind is not allowed; None if valid."""
    spec = _registry_events_for_control_type(control_type)
    if not spec["supported"]:
        et = spec.get("elementType") or control_type
        return {
            "success": False,
            "error": (
                f"Element type {et} does not support element interaction events "
                f"(registry events.supported is false). "
                f"Use get_element_event_kinds(element_guid) or "
                f"get_elementType_data({et!r}, 'events') before create_element_event."
            ),
            "registryEvents": spec,
        }
    if event_kind not in spec["kinds"]:
        et = spec.get("elementType") or control_type
        return {
            "success": False,
            "error": (
                f"eventKind {event_kind!r} is not supported for {et}. "
                f"Allowed kinds: {spec['kinds']}. "
                f"Read registry via get_element_event_kinds or "
                f"get_elementType_data({et!r}, 'events')."
            ),
            "registryEvents": spec,
        }
    return None


async def _fetch_element_raw(guid: str) -> dict:
    result = await _call_upstream(
        tool_name="componentElement_get", payload={"guid": str(guid)}
    )
    if not result.get("success"):
        raise RuntimeError(result.get("error") or "get_component_element failed")
    return unwrap_upstream_record(result)


async def _get_element_data(guid: str) -> dict:
    raw = await _fetch_element_raw(guid)
    element_text = json.loads(raw["elementText"])

    style = element_text.get("style", {}) or {}
    attrs = element_text.get("attrs", {}) or {}

    validation_obj = attrs.get("validation")
    rules = None
    if isinstance(validation_obj, dict) and isinstance(
        validation_obj.get("rules"), dict
    ):
        rules = validation_obj.get("rules")
    elif isinstance(attrs.get("rules"), dict):
        rules = attrs.get("rules")

    cleaned_attrs = {k: v for k, v in attrs.items() if k != "validation"}
    cleaned_attrs["rules"] = rules

    return {
        "info": {
            "controlType": raw.get("controlType"),
            "name": raw.get("name"),
            "englishName": raw.get("englishName"),
            "ownerComponentID": raw.get("ownerComponentID"),
            "parentElementId": raw.get("parentElementId"),
        },
        "style": style,
        "attrs": cleaned_attrs,
        "owner": raw.get("ownerComponentID"),
        "parent": raw.get("parentElementId"),
        "raw": raw,
    }


async def _element_event_scope(element_guid: str) -> dict:
    data = await _get_element_data(element_guid)
    return {
        "componentId": data["owner"],
        "componentElementId": element_guid,
    }


async def _list_events(
    component_id: str,
    *,
    component_element_id: str | None = None,
    event_types: list[str] | None = None,
) -> dict:
    payload: dict = {"componentId": component_id}
    if component_element_id:
        payload["componentElementId"] = component_element_id
    if event_types:
        payload["eventType"] = event_types
    try:
        return await _call_upstream("componentEvent_list", payload)
    except Exception as e:
        return {"success": False, "error": str(e)}


async def _create_event_upstream(payload: dict) -> dict:
    try:
        return await _call_upstream("componentEvent_create", payload)
    except Exception as e:
        return {"success": False, "error": str(e)}


async def _update_event_upstream(payload: dict) -> dict:
    return await _call_upstream("componentEvent_update", payload)


# =========================================================
# ---------------------- List / Get -----------------------
# =========================================================


@mcp.tool()
async def list_component_load_events(component_id: str):
    """
    List **initial-load** events on a component (`eventType=Load`).

    Shown in the designer under component details → events (page load).
    Use before `create_component_load_event` to avoid duplicates.

    Parameters:
      - component_id (required): component GUID.

    Read-only. No mutation.
    """
    return await _list_events(component_id, event_types=[EVENT_TYPE_LOAD])


@mcp.tool()
async def list_component_value_change_events(component_id: str):
    """
    List **value-change** events on a component (`eventType=Update`).

    These fire when watched component states, input properties, or app-store
    properties change. Use before `create_component_value_change_event`.

    Parameters:
      - component_id (required): component GUID.

    Read-only. No mutation.
    """
    return await _list_events(component_id, event_types=[EVENT_TYPE_UPDATE])


@mcp.tool()
async def list_element_events(element_guid: str):
    """
    List **element interaction** events on one UI element (`eventType=Element`).

    Each record includes `eventKind` (e.g. OnClick, OnChange).
    Use before `create_element_event` to avoid duplicate kinds on the element.
    Pair with `get_element_event_kinds` to confirm allowed `eventKind` values.

    Parameters:
      - element_guid (required): element GUID.

    Read-only. No mutation.
    """
    try:
        scope = await _element_event_scope(element_guid)
        return await _list_events(
            scope["componentId"],
            component_element_id=element_guid,
            event_types=[EVENT_TYPE_ELEMENT],
        )
    except Exception as e:
        return {"success": False, "error": str(e)}


@mcp.tool()
async def get_element_event_kinds(element_guid: str):
    """
    Return registry-backed element event support for one element instance.

    Reads `controlType` from upstream, resolves registry `events` (`supported`,
    `kinds`), and falls back to `implementsElementType` when the entry has no
    direct events.

    Call before `create_element_event` to pick a valid `eventKind`.

    Parameters:
      - element_guid (required): element GUID.

    Read-only. No mutation.
    """
    try:
        data = await _get_element_data(element_guid)
        control_type = data["info"].get("controlType")
        spec = _registry_events_for_control_type(control_type)
        return {
            "success": True,
            "elementGuid": element_guid,
            "controlType": control_type,
            "registryElementType": spec.get("elementType"),
            "implementsElementType": spec.get("implementsElementType"),
            "eventsFromType": spec.get("eventsFromType"),
            "supported": spec.get("supported"),
            "kinds": spec.get("kinds") or [],
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


@mcp.tool()
async def get_component_event(guid: str):
    """
    Get a single component event by GUID.

    Returns `eventType` (Load | Update | Element), `eventKind` (for Element),
  `stateList`, `propertyList`, `appStorePropertyList` (for UPDATE).

    Parameters:
      - guid (required): event GUID.

    Read-only. No mutation.
    """
    return await _call_upstream("componentEvent_get", {"guid": guid})


# =========================================================
# ------------------------ Create -------------------------
# =========================================================


@mcp.tool()
async def create_component_load_event(
    component_id: str,
    name: str,
    englishName: str,
    description: str | None = None,
):
    """
    Create a **component initial-load** event (`eventType=Load`).

    Runs when the component/page is first loaded. Attach run-queries
    (API calls, navigation, …) to the returned event guid in a follow-up step.

    Designer location: component details sidebar → Events → «لود صفحه».

    Parameters:
      - component_id (required): component GUID.
      - name (required): display label (e.g. «لود فرم»).
      - englishName (required): unique key — letters then optional digits
        (e.g. LoadForm, LoadUserList).
      - description (optional): human-readable note.

    Check `list_component_load_events` first — most components already have one.
    """
    payload: dict = {
        "componentId": component_id,
        "name": name,
        "englishName": englishName,
        "eventType": EVENT_TYPE_LOAD,
    }
    if description is not None:
        payload["description"] = description
    return await _create_event_upstream(payload)


@mcp.tool()
async def create_component_value_change_event(
    component_id: str,
    name: str,
    englishName: str,
    stateIds: list[str],
    propertyIds: list[str],
    appStorePropertyIds: list[str] | None = None,
    description: str | None = None,
):
    """
    Create a **value-change** event (`eventType=Update`).

    Fires when any watched component state, input property, or app-store
    property changes.

    Designer location: component details sidebar → Events → «تغییر متغیر / پارامتر».

    Parameters:
      - component_id (required): component GUID.
      - name, englishName (required): labels (englishName: letters + optional digits).
      - stateIds (required): component state GUIDs from `list_component_states`
        (send `[]` when none).
      - propertyIds (required): input property GUIDs from `list_component_properties`
        (send `[]` when none).
      - appStorePropertyIds (optional): app-store property GUIDs; defaults to `[]`.
      - description (optional).

    Use `list_component_value_change_events` before create to avoid duplicates.
    """
    payload: dict = {
        "componentId": component_id,
        "name": name,
        "englishName": englishName,
        "eventType": EVENT_TYPE_UPDATE,
        "stateList": stateIds,
        "propertyList": propertyIds,
        "appStorePropertyList": appStorePropertyIds if appStorePropertyIds is not None else [],
    }
    if description is not None:
        payload["description"] = description
    return await _create_event_upstream(payload)


@mcp.tool()
async def create_element_event(
    element_guid: str,
    eventKind: ElementEventKind,
    name: str,
    englishName: str,
    description: str | None = None,
):
    """
    Create an **element interaction** event (`eventType=Element`).

    Binds a user interaction handler to one element. `eventKind` must appear in
    the registry `events.kinds` for the element's control type — use
    `get_element_event_kinds(element_guid)` or
    `get_elementType_data(elementType, "events")` first.

    Designer location: element right sidebar → Events tab.

    Parameters:
      - element_guid (required): target element GUID.
      - eventKind (required): OnClick | OnChange | OnChangeCommitted |
        OnBlur | OnHover | OnFocus | OnNext | OnPrev.
      - name, englishName (required): labels.
      - description (optional).

    `componentId` is resolved from the element automatically.
    Only one event per `eventKind` per element — check `list_element_events` first.
    """
    try:
        data = await _get_element_data(element_guid)
        validation_error = _validate_element_event_kind(
            data["info"].get("controlType"), eventKind
        )
        if validation_error:
            return validation_error

        payload = await _element_event_scope(element_guid)
        payload.update(
            {
                "name": name,
                "englishName": englishName,
                "eventType": EVENT_TYPE_ELEMENT,
                "eventKind": eventKind,
            }
        )
        if description is not None:
            payload["description"] = description
        return await _create_event_upstream(payload)
    except Exception as e:
        return {"success": False, "error": str(e)}


# =========================================================
# ------------------------ Update -------------------------
# =========================================================


@mcp.tool()
async def update_component_load_event(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    description: str | None = None,
):
    """
    Update a Load event. Only send fields to change.

    Parameters:
      - guid (required): event GUID.
      - name, englishName, description (optional).
    """
    payload: dict = {"guid": guid, "eventType": EVENT_TYPE_LOAD}
    if name is not None:
        payload["name"] = name
    if englishName is not None:
        payload["englishName"] = englishName
    if description is not None:
        payload["description"] = description
    return await _update_event_upstream(payload)


@mcp.tool()
async def update_component_value_change_event(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    stateIds: list[str] | None = None,
    propertyIds: list[str] | None = None,
    appStorePropertyIds: list[str] | None = None,
    description: str | None = None,
):
    """
    Update an Update (value-change) event.

    Pass full replacement lists for `stateIds`, `propertyIds`, and
    `appStorePropertyIds` when changing watchers (same as designer edit).

    Parameters:
      - guid (required): event GUID.
      - name, englishName, description (optional).
      - stateIds, propertyIds, appStorePropertyIds (optional): replacement GUID lists.
    """
    payload: dict = {"guid": guid, "eventType": EVENT_TYPE_UPDATE}
    if name is not None:
        payload["name"] = name
    if englishName is not None:
        payload["englishName"] = englishName
    if description is not None:
        payload["description"] = description
    if stateIds is not None:
        payload["stateList"] = stateIds
    if propertyIds is not None:
        payload["propertyList"] = propertyIds
    if appStorePropertyIds is not None:
        payload["appStorePropertyList"] = appStorePropertyIds
    return await _update_event_upstream(payload)


@mcp.tool()
async def update_element_event(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    description: str | None = None,
):
    """
    Update an Element event metadata (name / englishName / description).

    `eventKind` is fixed at create time. Pass `componentElementId` only when
    moving bindings is supported by upstream (usually omit).

    Parameters:
      - guid (required): event GUID.
      - name, englishName, description (optional).
    """
    payload: dict = {"guid": guid, "eventType": EVENT_TYPE_ELEMENT}
    if name is not None:
        payload["name"] = name
    if englishName is not None:
        payload["englishName"] = englishName
    if description is not None:
        payload["description"] = description
    return await _update_event_upstream(payload)


# =========================================================
# ------------------------ Delete -------------------------
# =========================================================


@mcp.tool()
async def delete_component_event(guid: str):
    """
    Permanently delete any component event (Load, Update, or Element).

    Parameters:
      - guid (required): event GUID.

    Destructive. Cannot be undone.
    """
    return await _call_upstream("componentEvent_delete", {"guid": guid})


# =========================================================
# ---------------- Event operations (عملیات) --------------
# =========================================================

from servers.event_operation_tools import register_event_operation_tools

register_event_operation_tools(mcp)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
