"""Design System MCP — theme palette + element variants.

Mount: /design-system/mcp

Design System is an app-level theme package (not a marketplace). It owns:
  - Colors: 6 fixed Main colors + user Custom colors (light/dark)
  - Variants: named style/attr presets per controlType (e.g. BUTTON Submit/Cancel)

Style token rules (HARD):
  - Main: ``primary.main``, ``secondary.main``, ``success.main``,
    ``info.main``, ``warning.main``, ``error.main``
  - Custom: ``custom.<englishName>`` (e.g. ``custom.ali``)
"""
from __future__ import annotations

import json

from mcp.server.fastmcp import FastMCP

import settings
from core.control_type import DesignSystemControlType
from core.upstream import call_upstream as _call_upstream
from core.upstream import unwrap_upstream_record

mcp = FastMCP(
    settings.DESIGN_SYSTEM_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

MAIN_COLOR_NAMES = frozenset(
    {"primary", "secondary", "success", "info", "warning", "error"}
)

# ColorGroupEnum wire values (HotChocolate / GraphQL SCREAMING_SNAKE)
COLOR_GROUP_MAIN = "MAIN"
COLOR_GROUP_CUSTOM = "CUSTOM"


def _is_main_english_name(english_name: str | None) -> bool:
    return bool(english_name) and str(english_name).strip().lower() in MAIN_COLOR_NAMES


def _is_main_color_group(color_group: object | None) -> bool:
    """True when upstream colorGroup is MAIN (string enum or legacy 0)."""
    if color_group is None:
        return False
    if isinstance(color_group, bool):
        return False
    if isinstance(color_group, (int, float)):
        return int(color_group) == 0
    return str(color_group).strip().upper() == COLOR_GROUP_MAIN


def _dict_to_json_text(value: dict | None) -> str | None:
    """Serialize style/attribute dict to upstream JSON string (Studio UI does the same)."""
    if value is None:
        return None
    return json.dumps(value, ensure_ascii=False)


def _coerce_json_object(value: object | None) -> dict:
    """Parse styleText/attributeText from get (dict or JSON string) to a plain dict."""
    if value is None:
        return {}
    if isinstance(value, dict):
        return dict(value)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return {}
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return {}
        if isinstance(parsed, dict):
            return parsed
    return {}


def _registry_element(control_type: str) -> dict | None:
    """Resolve one elements_registry.json entry by SCREAMING elementType."""
    registry = settings.load_elements_registry()
    elements = registry.get("elements") or []
    canonical = str(control_type).strip()
    return next(
        (e for e in elements if e.get("elementType") == canonical),
        None,
    )


def _static_attrs_schema(control_type: str) -> tuple[list[dict], str | None]:
    """
    Registry ``static_attrs`` for a controlType (for agent discovery).

    If the entry has empty static_attrs and ``implementsElementType``, use that type.
    Returns (schema_list, attrs_from_element_type_or_None).
    """
    entry = _registry_element(control_type)
    if not entry:
        return [], None
    attrs = [a for a in (entry.get("static_attrs") or []) if isinstance(a, dict)]
    attrs_from = None
    if not attrs:
        impl = entry.get("implementsElementType")
        if isinstance(impl, str) and impl.strip():
            impl_entry = _registry_element(impl.strip())
            if impl_entry:
                attrs = [
                    a
                    for a in (impl_entry.get("static_attrs") or [])
                    if isinstance(a, dict)
                ]
                if attrs:
                    attrs_from = impl.strip()
    return attrs, attrs_from


async def _get_component_record(guid: str) -> tuple[dict | None, dict | None]:
    """Load designSystemComponent_get; returns (record, error_response)."""
    existing = await _call_upstream(
        tool_name="designSystemComponent_get", payload={"guid": guid}
    )
    if not existing.get("success"):
        return None, existing
    record = unwrap_upstream_record(existing) or {}
    if not record.get("guid") and not record.get("englishName"):
        return None, {"success": False, "error": f"Component not found: {guid}"}
    return record, None


def _update_component_base_payload(record: dict) -> dict:
    """englishName is required by UpdateDesignSystemComponentCommandValidator."""
    return {
        "guid": record.get("guid"),
        "englishName": record.get("englishName"),
        "name": record.get("name"),
    }


# =========================================================
# -------------------- Design System ----------------------
# =========================================================


@mcp.tool()
async def list_design_systems(name: str | None = None):
    """
    List Design Systems (سیستم طراحی) in the current workspace/project.

    Use first to discover a Design System GUID before colors/variants work,
    and before linking an app via ``update_app_setting(designSystemGuid=...)``.

    Read-only. No mutation.
    """
    payload: dict = {}
    if name:
        payload["name"] = name
    return await _call_upstream(tool_name="designSystem_list", payload=payload)


@mcp.tool()
async def get_design_system(guid: str):
    """Get one Design System by GUID. Read-only."""
    if not guid:
        return {"success": False, "error": "guid is required"}
    return await _call_upstream(
        tool_name="designSystem_get", payload={"guid": guid}
    )


@mcp.tool()
async def create_design_system(name: str, englishName: str):
    """
    Create a Design System. Backend seeds Main colors + some Custom defaults.

    After create, link the app:
      ``update_app_setting(appGuid, designSystemGuid=<new-guid>)``
    """
    if not name or not englishName:
        return {"success": False, "error": "name and englishName are required"}
    return await _call_upstream(
        tool_name="designSystem_create",
        payload={"name": name, "englishName": englishName},
    )


@mcp.tool()
async def update_design_system(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
):
    """Update Design System metadata (partial)."""
    if not guid:
        return {"success": False, "error": "guid is required"}
    payload: dict = {"guid": guid}
    if name is not None:
        payload["name"] = name
    if englishName is not None:
        payload["englishName"] = englishName
    return await _call_upstream(tool_name="designSystem_update", payload=payload)


@mcp.tool()
async def delete_design_system(guid: str):
    """Delete a Design System."""
    if not guid:
        return {"success": False, "error": "guid is required"}
    return await _call_upstream(
        tool_name="designSystem_delete", payload={"guid": guid}
    )


# =========================================================
# ------------------------ Colors -------------------------
# =========================================================


@mcp.tool()
async def list_design_system_colors(designSystemGuid: str):
    """
    List colors of a Design System.

    Main (6): primary, secondary, success, info, warning, error —
    only light/dark are editable.
    Custom: user-defined; referenced as ``custom.<englishName>`` in styles.

    Read-only. No mutation.
    """
    if not designSystemGuid:
        return {"success": False, "error": "designSystemGuid is required"}
    return await _call_upstream(
        tool_name="designSystemColor_list",
        payload={"designSystemGuid": designSystemGuid},
    )


@mcp.tool()
async def get_design_system_color(guid: str):
    """Get one Design System color by GUID. Read-only."""
    if not guid:
        return {"success": False, "error": "guid is required"}
    return await _call_upstream(
        tool_name="designSystemColor_get", payload={"guid": guid}
    )


@mcp.tool()
async def create_design_system_color(
    designSystemGuid: str,
    name: str,
    englishName: str,
    lightColor: str,
    darkColor: str,
):
    """
    Create a **Custom** color (ColorGroup=CUSTOM).

    Upstream: ``designSystemColor_create`` —
    designSystemGuid, name, englishName, lightColor, darkColor, colorGroup.

    HARD: cannot create Main colors (primary/secondary/success/info/warning/error).
    In styles use ``custom.<englishName>`` (not ``*.main``).
    """
    if not designSystemGuid or not name or not englishName:
        return {
            "success": False,
            "error": "designSystemGuid, name and englishName are required",
        }
    if _is_main_english_name(englishName):
        return {
            "success": False,
            "error": (
                f"'{englishName}' is a Main color and cannot be created. "
                "Main colors are seeded; only update lightColor/darkColor."
            ),
        }
    return await _call_upstream(
        tool_name="designSystemColor_create",
        payload={
            "designSystemGuid": designSystemGuid,
            "name": name,
            "englishName": englishName,
            "lightColor": lightColor,
            "darkColor": darkColor,
            "colorGroup": COLOR_GROUP_CUSTOM,
        },
    )


@mcp.tool()
async def update_design_system_color(
    guid: str,
    lightColor: str | None = None,
    darkColor: str | None = None,
    name: str | None = None,
    englishName: str | None = None,
):
    """
    Update a color.

    Upstream: ``designSystemColor_update`` —
    guid, englishName, colorGroup (required); name/lightColor/darkColor optional.
    No designSystemGuid on update.

    Main colors: only ``lightColor`` / ``darkColor`` (rename forbidden).
    Custom: name/englishName/light/dark allowed.
    """
    if not guid:
        return {"success": False, "error": "guid is required"}

    existing = await _call_upstream(
        tool_name="designSystemColor_get", payload={"guid": guid}
    )
    if not existing.get("success"):
        return existing
    record = unwrap_upstream_record(existing) or {}
    current_en = str(record.get("englishName") or "")
    is_main = _is_main_english_name(current_en) or _is_main_color_group(
        record.get("colorGroup")
    )

    if is_main:
        current_name = str(record.get("name") or current_en)
        if name is not None and str(name) != current_name:
            return {
                "success": False,
                "error": (
                    f"Main color '{current_en}' cannot be renamed. "
                    "Only lightColor/darkColor may change."
                ),
            }
        if englishName is not None and str(englishName) != current_en:
            return {
                "success": False,
                "error": (
                    f"Main color '{current_en}' cannot be renamed. "
                    "Only lightColor/darkColor may change."
                ),
            }
        payload: dict = {
            "guid": guid,
            "englishName": current_en,
            "name": current_name,
            "colorGroup": COLOR_GROUP_MAIN,
            "lightColor": (
                lightColor if lightColor is not None else record.get("lightColor")
            ),
            "darkColor": (
                darkColor if darkColor is not None else record.get("darkColor")
            ),
        }
        return await _call_upstream(
            tool_name="designSystemColor_update", payload=payload
        )

    next_en = englishName if englishName is not None else current_en
    if _is_main_english_name(str(next_en or "")):
        return {
            "success": False,
            "error": "Cannot rename a Custom color to a reserved Main englishName",
        }
    payload = {
        "guid": guid,
        "colorGroup": COLOR_GROUP_CUSTOM,
        "name": name if name is not None else record.get("name"),
        "englishName": next_en,
        "lightColor": lightColor if lightColor is not None else record.get("lightColor"),
        "darkColor": darkColor if darkColor is not None else record.get("darkColor"),
    }
    return await _call_upstream(
        tool_name="designSystemColor_update", payload=payload
    )


@mcp.tool()
async def delete_design_system_color(guid: str):
    """
    Delete a **Custom** color only.

    HARD: Main colors (primary/secondary/success/info/warning/error) cannot be deleted.
    """
    if not guid:
        return {"success": False, "error": "guid is required"}
    existing = await _call_upstream(
        tool_name="designSystemColor_get", payload={"guid": guid}
    )
    if not existing.get("success"):
        return existing
    record = unwrap_upstream_record(existing) or {}
    current_en = str(record.get("englishName") or "")
    if _is_main_english_name(current_en) or _is_main_color_group(
        record.get("colorGroup")
    ):
        return {
            "success": False,
            "error": f"Main color '{current_en}' cannot be deleted",
        }
    return await _call_upstream(
        tool_name="designSystemColor_delete", payload={"guid": guid}
    )


# =========================================================
# ------------------- Component variants ------------------
# =========================================================


@mcp.tool()
async def list_design_system_components(
    designSystemGuid: str,
    controlType: DesignSystemControlType | None = None,
):
    """
    List element design variants (e.g. BUTTON Submit/Cancel).

    Optional ``controlType`` is ``DesignSystemControlType`` (subset of
    ElementTypes allowed for Design System variants — see ui-builder
    ``componentFormConfig.elementJson``).

    In ``styleText``, use Main tokens as ``primary.main`` and Custom as
    ``custom.<englishName>``.

    Read-only. No mutation.
    """
    if not designSystemGuid:
        return {"success": False, "error": "designSystemGuid is required"}
    payload: dict = {"designSystemGuid": designSystemGuid}
    if controlType is not None:
        payload["controlType"] = controlType
    return await _call_upstream(
        tool_name="designSystemComponent_list",
        payload=payload,
    )


@mcp.tool()
async def get_design_system_component(guid: str):
    """Get one Design System component variant by GUID. Read-only."""
    if not guid:
        return {"success": False, "error": "guid is required"}
    return await _call_upstream(
        tool_name="designSystemComponent_get", payload={"guid": guid}
    )


@mcp.tool()
async def get_design_system_control_type_static_attrs(
    controlType: DesignSystemControlType,
):
    """
    Read ``static_attrs`` for a Design System variant controlType from
    ``elements_registry.json`` (same source as Component Design).

    **Always call this first** before create/update attrs so the agent knows
    which attributeText keys exist for that element — do not invent keys.

    Read-only. No mutation.
    """
    entry = _registry_element(controlType)
    if not entry:
        return {
            "success": False,
            "error": f"controlType '{controlType}' not found in element registry",
        }
    schema, attrs_from = _static_attrs_schema(controlType)
    return {
        "success": True,
        "data": {
            "controlType": controlType,
            "implementsElementType": entry.get("implementsElementType"),
            "attrsFromType": attrs_from,
            "static_attrs": schema,
        },
    }


@mcp.tool()
async def create_design_system_component(
    designSystemGuid: str,
    name: str,
    englishName: str,
    controlType: DesignSystemControlType,
    styleText: dict | None = None,
    attributeText: dict | None = None,
    isDefault: bool = False,
):
    """
    Create an element variant under a Design System.

    Upstream: ``designSystemComponent_create``.

    Before setting ``attributeText``, call
    ``get_design_system_control_type_static_attrs(controlType)`` and use only
    those keys. ``styleText`` uses design tokens (``primary.main``, …).
    Both are objects locally; stringified for the wire.
    """
    if not designSystemGuid or not name or not englishName:
        return {
            "success": False,
            "error": "designSystemGuid, name and englishName are required",
        }
    payload: dict = {
        "designSystemGuid": designSystemGuid,
        "name": name,
        "englishName": englishName,
        "controlType": controlType,
        "isDefault": isDefault,
    }
    style_text = _dict_to_json_text(styleText)
    attr_text = _dict_to_json_text(attributeText)
    if style_text is not None:
        payload["styleText"] = style_text
    if attr_text is not None:
        payload["attributeText"] = attr_text
    return await _call_upstream(
        tool_name="designSystemComponent_create", payload=payload
    )


@mcp.tool()
async def update_design_system_component(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
):
    """
    Update Design System component **metadata** only (name / englishName).

    For style → ``update_design_system_component_style``.
    For attrs → ``update_design_system_component_attrs``.
    """
    if not guid:
        return {"success": False, "error": "guid is required"}
    record, err = await _get_component_record(guid)
    if err:
        return err
    assert record is not None
    payload = _update_component_base_payload(record)
    if name is not None:
        payload["name"] = name
    if englishName is not None:
        payload["englishName"] = englishName
    return await _call_upstream(
        tool_name="designSystemComponent_update", payload=payload
    )


@mcp.tool()
async def update_design_system_component_style(guid: str, styleText: dict):
    """
    Update variant ``styleText`` (partial merge).

    Pass a style **object**; server merges onto existing styleText and
    stringifies for upstream. Use design tokens for theme colors
    (``error.main``, ``primary.main``, ``custom.<englishName>``).

    Registry props (``variant``, ``size``, …) belong in
    ``update_design_system_component_attrs``, not here.
    """
    if not guid:
        return {"success": False, "error": "guid is required"}
    if not styleText:
        return {"success": False, "error": "styleText is required (non-empty object)"}
    record, err = await _get_component_record(guid)
    if err:
        return err
    assert record is not None
    merged = {**_coerce_json_object(record.get("styleText")), **styleText}
    payload = _update_component_base_payload(record)
    payload["styleText"] = _dict_to_json_text(merged)
    return await _call_upstream(
        tool_name="designSystemComponent_update", payload=payload
    )


@mcp.tool()
async def update_design_system_component_attrs(guid: str, attributeText: dict):
    """
    Update variant ``attributeText`` (partial merge).

    **Always** call ``get_design_system_control_type_static_attrs`` for this
    variant's ``controlType`` first, then set only keys from that registry
    ``static_attrs`` list (same workflow as Component Design).
    """
    if not guid:
        return {"success": False, "error": "guid is required"}
    if not attributeText:
        return {
            "success": False,
            "error": "attributeText is required (non-empty object)",
        }
    record, err = await _get_component_record(guid)
    if err:
        return err
    assert record is not None
    merged = {**_coerce_json_object(record.get("attributeText")), **attributeText}
    payload = _update_component_base_payload(record)
    payload["attributeText"] = _dict_to_json_text(merged)
    return await _call_upstream(
        tool_name="designSystemComponent_update", payload=payload
    )


@mcp.tool()
async def delete_design_system_component(guid: str):
    """Delete a Design System component variant."""
    if not guid:
        return {"success": False, "error": "guid is required"}
    return await _call_upstream(
        tool_name="designSystemComponent_delete", payload={"guid": guid}
    )


@mcp.tool()
async def set_default_design_system_component(guid: str, isDefault: bool = True):
    """
    Set or clear default for a variant.

    Upstream: ``designSystemComponent_setDefault`` — guid, isDefault.
    """
    if not guid:
        return {"success": False, "error": "guid is required"}
    return await _call_upstream(
        tool_name="designSystemComponent_setDefault",
        payload={"guid": guid, "isDefault": isDefault},
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
