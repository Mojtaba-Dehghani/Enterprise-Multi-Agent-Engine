"""Element MCP — element tree CRUD, style, validation, data bindings.

Mount: /element/mcp
Component states/properties: component-server (/component/mcp).
Events: event-server (/event/mcp).
Visibility/enability advanced binding: element-server (after condition-server JsonLogic).
"""

from mcp.server.fastmcp import FastMCP
import json
from typing import Any, Literal

import settings
from core.control_type import ControlType
from core.types import (
    CreateElementInput,
    ElementJsonInput,
    ElementSectionInput,
    ElementStyleLocation,
    NestedChildElementInput,
)
from core.organ import (
    apply_root_overrides_to_organ_template,
    registry_entry_has_organ_template,
    split_organ_entry,
)
from core.placement import (
    is_form_loader_type,
    validate_create_placement,
)
from core.upstream import call_upstream as _call_upstream
from core.upstream import (
    unwrap_upstream_data,
    unwrap_upstream_list_items,
    unwrap_upstream_record,
)
from data.advanced_condition import (
    ADVANCED_CONDITION_MODEL,
    CONDITION_VALUE_CONDITIONAL,
    to_mcp_enability_payload,
    to_mcp_visibility_payload,
)

mcp = FastMCP(
    settings.ELEMENT_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

# =========================================================
# ---------------- Data Source Constants ------------------
# =========================================================

DATA_TYPE_PROPERTY_MAP = {
    "COMPONENT_PARAMETER": "componentParameter",
    "CONSTANT": "constant",
    "APP_ENVIRONMENT": "appEnvironment",
    "COMPONENT_STATE": "componentState",
}


# =========================================================
# -------------------- Error Handling ----------------------
# =========================================================


def _error_response(message: str):
    """Return structured error instead of raising exception (LLM-friendly)."""
    return {"success": False, "error": message}


def _success_response(data: Any):
    return {"success": True, "data": data}


# =========================================================
# --------------------- Core Helpers ----------------------
# =========================================================


async def _fetch_element_raw(guid: str) -> dict:
    """دریافت raw data یک المنت از سرویس MCP"""
    result = await _call_upstream(
        tool_name="componentElement_get", payload={"guid": str(guid)}
    )
    if not result.get("success"):
        raise ValueError(
            result.get("error")
            or f"get_component_element failed for guid={guid!r}"
        )
    data = result.get("data")
    if not isinstance(data, dict) or "data" not in data:
        raise ValueError(
            f"Element not found for guid={guid!r}. "
            "Pass the element GUID (not englishName). "
            "Resolve englishName with find_component_elements(component_id, search_text=...)."
        )
    return data["data"]


async def _get_element_data(guid: str) -> dict:
    """
    Single source of truth برای دریافت همه اطلاعات المنت.
    تمام getter ها باید از این تابع استفاده کنند.
    """
    raw = await _fetch_element_raw(guid)
    element_text = json.loads(raw["elementText"])

    style = element_text.get("style", {}) or {}
    attrs = element_text.get("attrs", {}) or {}

    # Normalize rules: support legacy "validation" structure if present
    validation_obj = attrs.get("validation")
    rules = None

    if isinstance(validation_obj, dict) and isinstance(
        validation_obj.get("rules"), dict
    ):
        rules = validation_obj.get("rules")
    elif isinstance(attrs.get("rules"), dict):
        rules = attrs.get("rules")

    # Clean attrs (remove legacy validation wrapper)
    cleaned_attrs = {k: v for k, v in attrs.items() if k != "validation"}

    # Ensure rules always exists as a flat attribute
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


def _load_registry():
    """Loader یکتا برای elements_registry (مسیر از settings/env)."""
    return settings.load_elements_registry()


def _resolve_registry_element(elements: list, element_type: str | None):
    """Match registry elementType (SCREAMING_SNAKE_CASE)."""
    if not element_type or not str(element_type).strip():
        return None
    canonical = str(element_type).strip()
    return next((e for e in elements if e.get("elementType") == canonical), None)


async def _normalize_kv_format(data: dict) -> dict:
    """
    اگر مقدار ساده ارسال شود (key: value)
    آن را به فرمت استاندارد سیستم تبدیل می‌کند:

    key: value  ➜  key: {"type": "static", "content": value}
    """
    normalized = {}

    for k, v in data.items():
        if isinstance(v, dict) and "type" in v:
            normalized[k] = v
        else:
            normalized[k] = {"type": "static", "content": v}

    return normalized


async def _merge_element_attrs(current_attrs: dict, new_data: dict):
    """Merge ایمن attrs برای جلوگیری از تکرار کد (بر اساس props یکپارچه)"""

    normalized = await _normalize_kv_format(new_data)
    merged = {**current_attrs, **normalized}

    return merged


def _invalidate_graph(owner: str | None) -> None:
    """Drop the cached component knowledge graph after a mutation.

    Element writes change the tree/bindings, so the per-session graph cache
    (shared in-process with knowledge-server) becomes stale. Invalidating here
    means the next `sync_component_graph` / `get_component_tree_overview`
    re-reads from upstream automatically. Best-effort; never fails the tool.
    """
    if not owner:
        return
    try:
        # Lazy import keeps element-server startup free of the heavy
        # knowledge package (torch/embeddings) until the first mutation.
        from knowledge.graph.instance import invalidate_component_graph

        invalidate_component_graph(str(owner))
    except Exception:
        pass


async def _reject_invalid_placement(
    *,
    child_element_type: str,
    parent_element_id: str,
    parent_element_type: str | None = None,
    form_loader_ancestor: bool | None = None,
) -> dict | None:
    """Return an error response if placement violates registry rules, else None."""
    parent_type = parent_element_type
    if parent_type is None:
        try:
            parent_data = await _get_element_data(parent_element_id)
            parent_type = (parent_data.get("info") or {}).get("controlType")
        except Exception as exc:
            return _error_response(str(exc))

    message = await validate_create_placement(
        child_element_type=child_element_type,
        parent_element_type=parent_type,
        parent_element_id=parent_element_id,
        form_loader_ancestor=form_loader_ancestor,
        fetch_element=_get_element_data,
    )
    if message:
        return _error_response(message)
    return None


def _element_brief(item: dict) -> dict:
    return {
        "guid": item.get("guid"),
        "controlType": item.get("controlType"),
        "name": item.get("name"),
        "englishName": item.get("englishName"),
        "parentElementId": item.get("parentElementId"),
    }


async def _created_subtree(owner: str, parent_guid: str | None) -> dict:
    """Re-fetch the owner's elements and return the new parent + direct children.

    `componentOrganElement_create` only echoes the parent record, so the
    children guids are not in the create response. We re-read the element list
    and return the freshly created parent plus its immediate children (with
    guids) so subsequent calls (bindings, updates, events) can target them.
    Best-effort: returns {} on any failure.
    """
    if not parent_guid:
        return {}
    try:
        result = await _call_upstream(
            tool_name="componentElement_list",
            payload={"componentId": str(owner)},
        )
        items = result["data"]["data"]["items"]
    except Exception:
        return {}

    parent: dict | None = None
    children: list[dict] = []
    for item in items:
        if item.get("guid") == parent_guid:
            parent = _element_brief(item)
        elif item.get("parentElementId") == parent_guid:
            children.append(_element_brief(item))

    return {"parent": parent, "children": children}


# =========================================================
# --------------------- Element Tools ---------------------
# =========================================================


@mcp.tool()
async def get_element_data(
    guid: str,
    section: Literal[
        "info", "style", "attrs", "validation", "parent", "owner", "raw", "full"
    ],
):
    """
    Read element data.

    Input:
    {"guid":"string","section":"info|style|attrs|validation|parent|owner|raw"}

    Returns only requested section.
    No mutation.
    """
    try:
        data = await _get_element_data(guid)

        if section == "full":
            return {"success": True, "data": data}

        return {"success": True, "data": data.get(section)}

    except Exception as e:
        return _error_response(str(e))


@mcp.tool()
async def get_elements(
    componentId: str,
    elementType: str | None = None,
    attrs: ElementJsonInput = None,
    style: ElementJsonInput = None,
    section: Literal["basic", "full"] = "basic",
):
    """
    List elements in component.

    Input:
    {"componentId":"string","elementType":null|"string",
     "attrs":object|null,"style":object|null,
     "section":"basic|full"}

    attrs/style are flat objects.
    Filters check key existence only.
    basic → guid + controlType.
    full → raw items.
    No mutation.
    """
    # --- Backward compatibility guard ---
    # Some agents may incorrectly nest componentId inside attrs
    if componentId is None and isinstance(attrs, dict) and "componentId" in attrs:
        componentId = attrs.pop("componentId")

    if componentId is None:
        return _error_response("componentId is required for get_elements")

    try:
        result = await _call_upstream(
            tool_name="componentElement_list",
            payload={"componentId": str(componentId)},
        )
    except Exception as e:
        return _error_response(str(e))

    items = result["data"]["data"]["items"]
    filtered = []

    for item in items:
        element_text = json.loads(item["elementText"])

        if elementType and item["controlType"] != elementType:
            continue

        # ---- Normalize attrs input ----
        if isinstance(attrs, str):
            if attrs.strip() == "":
                attrs = None
            else:
                attrs = json.loads(attrs)

        # ---- Normalize style input ----
        if isinstance(style, str):
            if style.strip() == "":
                style = None
            else:
                style = json.loads(style)

        if attrs:
            if not all(
                k in (element_text.get("attrs", {}) or {}) for k in attrs.keys()
            ):
                continue

        if style:
            if not all(
                k in (element_text.get("style", {}) or {}) for k in style.keys()
            ):
                continue

        if section == "basic":
            filtered.append({"guid": item["guid"], "controlType": item["controlType"]})
        else:
            filtered.append(item)

    return {"success": True, "data": filtered}


# =========================================================
# -------------------- Registry Tools ---------------------
# =========================================================


@mcp.tool()
async def get_all_elements_data():
    """
    Read elements registry index (elements_registry.json).

    Returns all elementType names and descriptions.
    For schema details (static_attrs, dynamic_attrs, children rules), use
    get_elementType_data(elementType, section).

    No mutation.
    """
    registry = _load_registry()
    elements = registry["elements"]

    return {
        "success": True,
        "data": [
            {"elementType": e["elementType"], "description": e["description"]}
            for e in elements
        ],
    }


@mcp.tool()
async def get_elementType_data(
    elementType: ControlType,
    section: Literal[
        "description",
        "static_attrs",
        "dynamic_attrs",
        "dataSource",
        "dataList",
        "childrenElementTypes",
        "parentElementTypes",
        "events",
        "visibility",
        "enability",
        "category",
        "implementsElementType",
        "organ",
        "full",
    ],
):
    """
    Read one elementType from elements_registry.json (source of truth).

    Input:
    {"elementType":"TEXT_BOX|BUTTON|LAYOUT|…",
     "section":"description|static_attrs|dynamic_attrs|dataSource|dataList|
                childrenElementTypes|parentElementTypes|events|organ|
                category|implementsElementType|full"}

    Registry fields:
    - elementType: registry type id (e.g. TEXT_BOX, DATA_GRID, LAYOUT)
    - description: element purpose and behavior
    - selfClosing: true = no children; false = may have children
    - childrenElementTypes: "ALL" | [allowed types] | [] (no children)
    - parentElementTypes: (if present) allowed parent types
    - category: designer palette category
    - implementsElementType: (if present) behaves like another type for attrs/events
    - events: { supported, kinds } — element interaction event kinds (OnClick, …)
    - static_attrs: fixed props on elementText.attrs
    - dynamic_attrs: bindable props on elementText.attrs
    - dataSource: primary data source (designer Public tab — منبع داده); use supported/valueType
    - dataList: list/options data source (designer Public tab — لیست داده); use supported/valueType

    Only attribute names listed in static_attrs or dynamic_attrs may be set on attrs.

    section behavior:
    description → description text.
    static_attrs → static attribute schema (name, type, description, possibleValues).
    dynamic_attrs → dynamic attribute schema.
    dataSource → dataSource capability schema (supported, valueType, description, …).
    dataList → dataList capability schema (supported, valueType, description, …).
    childrenElementTypes → allowed child element types.
    parentElementTypes → allowed parent element types.
    events → supported element event kinds for create_element_event.
    visibility → show/hide wizard (visibilityValue*); CONDITIONAL uses ComponentCondition.
    enability → disabled wizard (enabilityValue*); CONDITIONAL uses ComponentCondition.
    category → designer palette grouping.
    implementsElementType → canonical type when this type reuses another's behavior.
    organ → hasOrganTemplate + organTemplate subtree (create_element uses organ API).
    full → complete registry entry for the elementType.

    No mutation.
    """
    registry = _load_registry()
    elements = registry["elements"]

    specific = _resolve_registry_element(elements, elementType)

    if not specific:
        if elementType:
            return {"success": False, "message": f"elementType {elementType} not found"}
        else:
            return {"success": False, "message": "elementType is required"}

    if section == "description":
        return {"success": True, "data": specific.get("description")}

    if section == "static_attrs":
        return {"success": True, "data": specific.get("static_attrs")}

    if section == "dynamic_attrs":
        return {"success": True, "data": specific.get("dynamic_attrs")}

    if section == "dataSource":
        return {"success": True, "data": specific.get("dataSource")}

    if section == "dataList":
        return {"success": True, "data": specific.get("dataList")}

    if section == "childrenElementTypes":
        return {"success": True, "data": specific.get("childrenElementTypes")}

    if section == "parentElementTypes":
        return {"success": True, "data": specific.get("parentElementTypes")}

    if section == "events":
        return {"success": True, "data": specific.get("events")}

    if section == "visibility":
        return {"success": True, "data": specific.get("visibility")}

    if section == "enability":
        return {"success": True, "data": specific.get("enability")}

    if section == "category":
        return {"success": True, "data": specific.get("category")}

    if section == "implementsElementType":
        return {"success": True, "data": specific.get("implementsElementType")}

    if section == "organ":
        if not specific.get("hasOrganTemplate"):
            return {
                "success": True,
                "data": {
                    "hasOrganTemplate": False,
                    "organTemplate": None,
                },
            }
        return {
            "success": True,
            "data": {
                "hasOrganTemplate": True,
                "organTemplate": specific.get("organTemplate"),
                "description": (
                    "create_element uses create_organ_component_element for this type — "
                    "the full designer subtree is created in one call (ui-builder organJson)."
                ),
            },
        }

    if section == "full":
        return {"success": True, "data": specific}


# =========================================================
# ---------------------- Update Tools ---------------------
# =========================================================


async def _update_element_attrs_style(
    element_text: Any,
    attrs: ElementJsonInput = None,
    style: ElementJsonInput = None,
    validation: ElementJsonInput = None,
    location: ElementStyleLocation = "general",
):
    """
    Update element (partial update).

    Input:
    {
      "element_text":Any,
      "attrs":object|null,
      "style":object|null,
      "validation":object|null,
      "location":"general|xs|sm|md|lg|xl|hover"
    }

    --- attrs ---
    Flat key/value object.
    Example:
      {"children":"Text"}

    --- style ---
    Flat key/value object. "location" applies only to style.
    Example:
      {"color":"red"}

    --- validation (simple + smart format) ---
    Allowed keys only:
      required, pattern, maxLength, minLength, validate

    Simple format:
      {"required":true,"pattern":"email"}

    Custom message format:
      {
        "required":{"value":true,"message":"This field is required"},
        "pattern":{"value":"^[0-9]{10}$","message":"Must be 10 digits"}
      }

    pattern may be:
      - "email" (internal shortcut)
      - Any custom regex string

    validate must be a string function.

    The complex structure (rules → type → content)
    is generated automatically on the server.

    Only provided fields are updated (partial update).
    """

    section = ElementSectionInput(
        attrs=attrs, style=style, validation=validation, location=location
    )

    try:
        attrs_data, style_data, validation_data = await section.normalized_values()
    except Exception as e:
        return _error_response(f"Invalid JSON input: {str(e)}")

    current_attrs = element_text.get("attrs", {}) or {}
    current_style = element_text.get("style", {}) or {}
    new_attrs = current_attrs
    new_style = current_style
    updated = False

    # ---- Update attrs ----
    if attrs_data:
        new_attrs = await _merge_element_attrs(new_attrs, attrs_data)
        updated = True

    # ---- Simple validation input (LLM-friendly) ----
    if validation_data:
        if not isinstance(validation_data, dict):
            return _error_response("validation must be an object")

        allowed_keys = {"required", "pattern", "maxLength", "minLength", "validate"}
        if not set(validation_data.keys()).issubset(allowed_keys):
            return _error_response("validation contains invalid keys")

        content = {}

        default_messages = {
            "required": "مقدار اجباری است",
            "pattern": "الگو رعایت نشده است",
            "maxLength": "حداکثر طول کاراکتر رعایت نشده است",
            "minLength": "حداقل طول کاراکتر رعایت نشده است",
        }

        email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$"

        for key, value in validation_data.items():
            # custom function validator
            if key == "validate":
                if not isinstance(value, str):
                    return _error_response("validate must be a string function")
                content[key] = value
                continue

            # allow object format: { value: ..., message: ... }
            if isinstance(value, dict):
                if "value" not in value:
                    return _error_response(f"validation.{key} must contain 'value'")
                rule_value = value.get("value")
                rule_message = value.get("message") or default_messages.get(key)
            else:
                rule_value = value
                rule_message = default_messages.get(key)

            # pattern shortcut
            if key == "pattern" and rule_value == "email":
                rule_value = email_pattern

            content[key] = {"value": rule_value, "message": rule_message}

        final_rules = {"type": "static", "content": content}

        # Store rules directly as attribute (no validation wrapper)
        new_attrs = await _merge_element_attrs(new_attrs, {"rules": final_rules})
        updated = True

    # ---- Update style with location ----
    if style_data:
        normalized_style = await _normalize_kv_format(style_data)

        media_map = {
            "xs": "@media screen and (max-width: 600px)",
            "sm": "@media screen and (max-width: 900px) and (min-width: 600px)",
            "md": "@media screen and (max-width: 1200px) and (min-width: 900px)",
            "lg": "@media screen and (max-width: 1536px) and (min-width: 1200px)",
            "xl": "@media (min-width: 1536px)",
        }

        if location == "general":
            current_style = {**current_style, **normalized_style}

        elif location == "hover":
            current_style.setdefault("&:hover", {})
            current_style["&:hover"] = {**current_style["&:hover"], **normalized_style}

        elif location in media_map:
            key = media_map[location]
            current_style.setdefault(key, {})
            current_style[key] = {**current_style[key], **normalized_style}

        new_style = current_style
        updated = True

    if updated:
        return {
            "success": True,
            "data": {
                "new_attrs": new_attrs if new_attrs else {},
                "new_style": new_style if new_style else {},
            },
        }

    return {"success": False, "message": "هیچ مقداری برای بروزرسانی ارسال نشده است."}


async def _persist_element_section(
    guid: str,
    *,
    attrs: ElementJsonInput = None,
    style: ElementJsonInput = None,
    validation: ElementJsonInput = None,
    location: ElementStyleLocation = "general",
    persist_attrs: bool = False,
    persist_style: bool = False,
):
    """Load element, apply section merge, persist only the requested upstream fields."""
    try:
        data = await _get_element_data(guid)
        element_text = json.loads(data["raw"]["elementText"])
    except Exception as e:
        return _error_response(str(e))

    result = await _update_element_attrs_style(
        element_text, attrs, style, validation, location
    )
    if not result.get("success"):
        return result

    payload = result["data"]
    owner = data["owner"]

    if persist_attrs:
        new_attrs = payload.get("new_attrs") or {}
        try:
            await _call_upstream(
                payload={
                    "guid": str(guid),
                    "componentGuid": owner,
                    "attrs": json.dumps(new_attrs),
                },
                tool_name="componentElementAttr_update",
            )
        except Exception as e:
            return _error_response(f"Failed to update attrs: {e}")

    if persist_style:
        new_style = payload.get("new_style") or {}
        try:
            await _call_upstream(
                payload={
                    "guid": str(guid),
                    "componentGuid": owner,
                    "style": json.dumps(new_style),
                },
                tool_name="componentElementStyle_update",
            )
        except Exception as e:
            return _error_response(f"Failed to update style: {e}")

    _invalidate_graph(owner)
    return {"success": True, "message": "بروزرسانی با موفقیت انجام شد."}


@mcp.tool()
async def update_element_attrs(guid: str, attrs: dict | str):
    """
    Update element static attrs (partial merge).

    `attrs` is a flat key/value object (or JSON string).
    Example: `{"children": "Text"}`

    Only keys from registry `static_attrs` for this elementType.
    Do not use for dynamic attrs, dataSource, dataList, or visibility.
    """
    if not guid:
        return _error_response("guid is required")
    if attrs is None or attrs == "" or attrs == {}:
        return _error_response("attrs is required")
    return await _persist_element_section(guid, attrs=attrs, persist_attrs=True)


@mcp.tool()
async def update_element_style(
    guid: str,
    style: dict | str,
    location: ElementStyleLocation,
):
    """
    Update element style for one location (partial merge).

    Parameters:
      - guid (required)
      - style (required): flat key/value object, e.g. `{"color": "red"}`
      - location (required): `general` | `xs` | `sm` | `md` | `lg` | `xl` | `hover`

    Call once per location when applying general + responsive + hover.
    Grid breakpoint sizes for LayoutCell go in attrs, not style.
    """
    if not guid:
        return _error_response("guid is required")
    if style is None or style == "" or style == {}:
        return _error_response("style is required")
    if not location:
        return _error_response(
            "location is required (general|xs|sm|md|lg|xl|hover)"
        )
    return await _persist_element_section(
        guid, style=style, location=location, persist_style=True
    )


@mcp.tool()
async def update_element_validation(guid: str, validation: dict | str):
    """
    Update element validation rules (stored as attrs.rules).

    Allowed keys only: `required`, `pattern`, `maxLength`, `minLength`, `validate`.

    Simple format:
      {"required": true, "pattern": "email"}

    Custom message format:
      {
        "required": {"value": true, "message": "This field is required"},
        "pattern": {"value": "^[0-9]{10}$", "message": "Must be 10 digits"}
      }

    `pattern` may be `"email"` (shortcut) or a custom regex string.
    `validate` must be a string function.
    The rules → type → content structure is generated on the server.
    """
    if not guid:
        return _error_response("guid is required")
    if validation is None or validation == "" or validation == {}:
        return _error_response("validation is required")
    return await _persist_element_section(
        guid, validation=validation, persist_attrs=True
    )


@mcp.tool()
async def update_element_name(element_guid: str, name: str):
    """
    Update the element's display name in the designer tree.

    Changes only the tree label (`name` column) — not `englishName`, attrs, or style.
    `name` may be any language (Persian, English, etc.).
    Use `update_element_attrs` / `update_element_style` for attribute/style changes.

    Upstream: `componentElementName_update`.
    """
    if not element_guid or not name:
        return _error_response("element_guid and name are required")

    try:
        owner = (await _get_element_data(element_guid))["owner"]
    except Exception as e:
        return _error_response(str(e))

    result = await _call_upstream(
        tool_name="componentElementName_update",
        payload={"guid": str(element_guid), "name": name},
    )
    if not result.get("success"):
        return result

    _invalidate_graph(owner)
    return {"success": True, "guid": str(element_guid), "name": name}


async def _resolve_embedded_component_english_name(component_guid: str) -> str:
    """Load embedded component englishName via catalog resolve_component."""
    result = await _call_upstream(
        tool_name="componentOfApp_get",
        payload={"resourceType": "NORMAL", "resourceGuid": str(component_guid)},
    )
    if not result.get("success"):
        raise RuntimeError(result.get("error") or "resolve_component failed")
    record = unwrap_upstream_record(result)
    english_name = record.get("englishName")
    if not english_name:
        raise RuntimeError(
            f"englishName not found for embedded component {component_guid}"
        )
    return str(english_name)


def _build_embedded_component_element_text(
    embedded_english_name: str,
    parent_element_id: str,
) -> str:
    """KDL elementText for a custom component placeholder (matches designer drag)."""
    return json.dumps(
        {
            "elementType": embedded_english_name,
            "selfClosing": True,
            "attrs": {},
            "style": {},
            "children": [],
            "parentId": parent_element_id,
            "dependency": {
                "type": "local",
                "path": f"./{embedded_english_name}.jsx",
            },
        },
        ensure_ascii=False,
    )


@mcp.tool()
async def embed_component(
    parent_element_id: str,
    embedded_component_id: str,
    order_in_parent: int = 1,
):
    """
    Embed another component inside the current component tree.

    Creates a `PlaceHolder` element via `componentElement_create` with:
      - `controlType` = PlaceHolder
      - `elementType` = Custom
      - `customComponentID` = `embedded_component_id` (GUID of the component to embed)

    Resolve `embedded_component_id` with `list_components` / `componentOfApp_get` on
    **component-catalog-server** (`resourceType="NORMAL"`).

  Before embed: `can_place_element(parent_type, "PLACE_HOLDER")` on knowledge-server.
    After create: bind the embedded component's input properties if needed
    (`list_component_properties` on the embedded component → related binding rows).
    """
    if not parent_element_id or not embedded_component_id:
        return _error_response(
            "parent_element_id and embedded_component_id are required"
        )

    try:
        parent_data = await _get_element_data(parent_element_id)
        owner = parent_data["owner"]
        embedded_english_name = await _resolve_embedded_component_english_name(
            embedded_component_id
        )
    except Exception as e:
        return _error_response(str(e))

    element_text = _build_embedded_component_element_text(
        embedded_english_name, parent_element_id
    )

    result = await _call_upstream(
        tool_name="componentElement_create",
        payload={
            "ownerComponentID": str(owner),
            "parentElementId": str(parent_element_id),
            "controlType": "PLACE_HOLDER",
            "elementType": "CUSTOM",
            "customComponentID": str(embedded_component_id),
            "elementText": element_text,
            "orderInParent": order_in_parent,
            "name": "",
            "englishName": "",
            "description": "",
        },
    )
    if not result.get("success"):
        return result

    created = unwrap_upstream_record(result)
    _invalidate_graph(owner)
    return {
        "success": True,
        "data": created,
        "guid": created.get("guid"),
        "embeddedComponentId": str(embedded_component_id),
        "embeddedEnglishName": embedded_english_name,
    }


# =========================================================
# -------------------- Create / Delete --------------------
# =========================================================


async def _create_element_data(
    element_input: CreateElementInput | NestedChildElementInput,
    children: list[CreateElementInput | NestedChildElementInput] | None = None,
):
    try:
        attrs_data, style_data, validation_data = (
            await element_input.normalized_values()
        )
    except Exception as e:
        return _error_response(f"Invalid JSON input: {str(e)}")

    canonical_type = (
        str(element_input.elementType).strip()
        if element_input.elementType
        else None
    )
    if not canonical_type:
        return _error_response(f"Unknown elementType: {element_input.elementType}")

    registry = _load_registry()
    default = next(
        (
            e["defaultElementText"]
            for e in registry["elements"]
            if e["elementType"] == canonical_type
        ),
        None,
    )
    if default is None:
        return _error_response(f"Unknown elementType: {element_input.elementType}")

    element_text = json.loads(json.dumps(default))

    if attrs_data or style_data or validation_data:
        result = await _update_element_attrs_style(
            element_text,
            attrs_data,
            style_data,
            validation_data,
            element_input.location,
        )
        if not result.get("success"):
            message = result.get("error") or result.get("message") or "Update failed"
            return _error_response(message)

        payload = result["data"]
        if payload.get("new_attrs"):
            element_text["attrs"] = payload["new_attrs"]
        if payload.get("new_style"):
            element_text["style"] = payload["new_style"]

    children_data = []
    for item in children or []:
        child_input = _coerce_nested_child(item)
        child_result = await _create_element_data(child_input)
        if not child_result.get("success"):
            return child_result
        children_data.append(child_result["data"])

    return _success_response(
        {
            "elementText": json.dumps(element_text),
            "controlType": canonical_type,
            "elementType": "PUBLIC",
            "children": children_data,
        }
    )


def _coerce_nested_child(
    raw: CreateElementInput | NestedChildElementInput | dict,
) -> NestedChildElementInput:
    """Normalize a nested child — drop parentElementId if a dict still has it."""
    if isinstance(raw, NestedChildElementInput):
        return raw
    if isinstance(raw, CreateElementInput):
        return NestedChildElementInput(
            elementType=raw.elementType,
            attrs=raw.attrs,
            style=raw.style,
            validation=raw.validation,
            location=raw.location,
        )
    payload = dict(raw)
    payload.pop("parentElementId", None)
    return NestedChildElementInput(**payload)


async def _create_element_via_organ(
    owner: str,
    element_input: CreateElementInput,
    registry_entry: dict,
) -> dict:
    """Create a composite element using organTemplate (designer organJson flow)."""
    try:
        attrs_data, style_data, validation_data = (
            await element_input.normalized_values()
        )
    except Exception as e:
        return _error_response(f"Invalid JSON input: {str(e)}")

    elements_tree, component_states, run_queries = split_organ_entry(
        registry_entry["organTemplate"]
    )

    organ_payload = await apply_root_overrides_to_organ_template(
        elements_tree,
        attrs_data=attrs_data,
        style_data=style_data,
        validation_data=validation_data,
        location=element_input.location,
        update_element_attrs_style=_update_element_attrs_style,
    )
    if isinstance(organ_payload, dict) and organ_payload.get("success") is False:
        return organ_payload

    upstream_payload: dict[str, Any] = {
        "ownerComponentID": owner,
        "parentElementId": element_input.parentElementId,
        "componentElements": organ_payload,
    }
    if component_states:
        upstream_payload["componentStates"] = component_states
    if run_queries:
        upstream_payload["runQueries"] = run_queries

    status = await _call_upstream(
        payload=upstream_payload,
        tool_name="componentOrganElement_create",
    )
    if not status.get("success"):
        return status

    upstream = status.get("data") or {}
    parent_guid = (upstream.get("data") or {}).get("guid")
    created = await _created_subtree(owner, parent_guid)
    _invalidate_graph(owner)
    return {"success": True, "data": upstream, "created": created, "organ": True}


@mcp.tool()
async def create_element(element_input: CreateElementInput):
    """
    Create one element in one upstream round-trip.

    Elements with **organTemplate** in the registry (FormLoader, GridContainer,
    DataGridAdvance, HyperLink, PopupContainer, Captcha) are created via
    `componentOrganElement_create` — the full designer subtree (e.g. FormLoader +
    LayoutRow + LayoutCell) in a single call, matching ui-builder organJson drag.

    All other types use `componentElement_create` (single node).

    Prefer `create_nested_elements` when building a custom parent plus multiple
    children that are **not** covered by a registry organTemplate.

    For custom FormLoader trees (e.g. FormLoader → SteperContainer), use
    `create_nested_elements` — bare `create_element(FormLoader)` expands the
    organTemplate (FormLoader → LayoutRow → LayoutCell) and is wrong for wizards.

    **Hard gate:** registry `can_place` + FormLoader-ancestor rules run before
    the upstream write. Invalid Layout/Steper/FORM placements are rejected.

    Input:
        element_input: CreateElementInput (elementType, parentElementId, optional attrs/style/validation)

    Returns:
        {"success": true, "data": {...}} with new element guid.
        Organ types also return `created` (parent + direct children guids) and `organ: true`.
    """

    try:
        owner_data = await _get_element_data(element_input.parentElementId)
        owner = owner_data["owner"]
        parent_type = (owner_data.get("info") or {}).get("controlType")
    except Exception as e:
        return _error_response(str(e))

    placement_err = await _reject_invalid_placement(
        child_element_type=element_input.elementType,
        parent_element_id=element_input.parentElementId,
        parent_element_type=parent_type,
    )
    if placement_err:
        return placement_err

    registry = _load_registry()
    registry_entry = _resolve_registry_element(
        registry["elements"], element_input.elementType
    )
    if registry_entry_has_organ_template(registry_entry):
        return await _create_element_via_organ(owner, element_input, registry_entry)

    element_data = await _create_element_data(element_input)

    if not element_data.get("success"):
        return _error_response(element_data.get("error") or element_data.get("message"))

    element_text = element_data["data"]["elementText"]
    control_type = element_data["data"]["controlType"]

    status = await _call_upstream(
        payload={
            "ownerComponentID": owner,
            "parentElementId": element_input.parentElementId,
            "controlType": control_type,
            "elementText": element_text,
        },
        tool_name="componentElement_create",
    )

    if status.get("success"):
        _invalidate_graph(owner)

    return status


@mcp.tool()
async def create_nested_elements(
    element_input: CreateElementInput, children: list[NestedChildElementInput]
):
    """
      Create a **parent element and all its direct children** in **one** upstream call.

    **Preferred** when the Tree JSON has a node with multiple children to create at once
    (form row + inputs, toolbar + buttons, container + labels, etc.).

      Do NOT call `create_element` repeatedly for each child when they share the same
      new parent — one `create_nested_elements` replaces N+1 sequential `create_element` calls.

      Scope: one parent level + its immediate children per call. For deeper trees, call
      bottom-up (deepest subtree first) or one nested call per subtree level.

      **Semantics:** `element_input` is always a **new** parent node. Children attach
      to that new parent — never to `element_input.parentElementId` directly.
      Children must **not** include ``parentElementId`` (schema: NestedChildElementInput).
      To create N siblings under an **existing** parent, use N× `create_element`
      (or create the real container first, then nest under it). Do **not** set
      `element_input.elementType` to the same type as the siblings when you meant
      those siblings to hang under an existing container (e.g. SteperElements
      under SteperContainer).

      **Hard gate:** validates (1) new parent under existing `parentElementId`,
      (2) each child under the new parent type, including FormLoader-ancestor rules.

      Input:
          element_input: parent CreateElementInput (parentElementId = existing guid in tree)
          children: list of NestedChildElementInput
            (elementType + optional attrs/style/validation — **no** parentElementId)

      Returns:
          {"success": true, "data": <upstream status>, "created": {"parent": {...},
           "children": [...]}}
          `created` is re-fetched after the write and carries the **guids** of the
          new parent and its direct children (use these in later calls). The
          component graph cache is invalidated so the next tree read is fresh.
    """

    try:
        owner_data = await _get_element_data(element_input.parentElementId)
        owner = owner_data["owner"]
        existing_parent_type = (owner_data.get("info") or {}).get("controlType")
    except Exception as e:
        return _error_response(str(e))

    parent_placement_err = await _reject_invalid_placement(
        child_element_type=element_input.elementType,
        parent_element_id=element_input.parentElementId,
        parent_element_type=existing_parent_type,
    )
    if parent_placement_err:
        return parent_placement_err

    # Children attach to the *new* parent, not the existing grandparent.
    new_parent_is_form_loader = is_form_loader_type(element_input.elementType)
    form_loader_for_children = new_parent_is_form_loader
    if not form_loader_for_children:
        # Existing attachment point (or its ancestors) may already be under FormLoader.
        from core.placement import has_form_loader_ancestor

        form_loader_for_children = await has_form_loader_ancestor(
            element_input.parentElementId, fetch_element=_get_element_data
        ) or is_form_loader_type(existing_parent_type)

    coerced_children: list[NestedChildElementInput] = []
    for index, raw_child in enumerate(children or []):
        child_input = _coerce_nested_child(raw_child)
        coerced_children.append(child_input)
        child_err = await validate_create_placement(
            child_element_type=child_input.elementType,
            parent_element_type=element_input.elementType,
            parent_element_id=element_input.parentElementId,
            form_loader_ancestor=form_loader_for_children,
        )
        if child_err:
            return _error_response(
                f"children[{index}] ({child_input.elementType}): {child_err}"
            )

    element_result = await _create_element_data(element_input, coerced_children)
    if not element_result.get("success"):
        return element_result

    status = await _call_upstream(
        payload={
            "ownerComponentID": owner,
            "parentElementId": element_input.parentElementId,
            "componentElements": element_result["data"],
        },
        tool_name="componentOrganElement_create",
    )
    if not status.get("success"):
        return status

    upstream = status.get("data") or {}
    parent_guid = (upstream.get("data") or {}).get("guid")
    created = await _created_subtree(owner, parent_guid)
    _invalidate_graph(owner)
    return {"success": True, "data": upstream, "created": created}


@mcp.tool()
async def delete_element(guid: str):
    """
    Delete element.

    Input:
    {"guid":"string"}

    Permanently removes element.
    """
    data = await _get_element_data(guid)

    await _call_upstream(
        payload={"guid": str(guid), "componentId ": data["owner"]},
        tool_name="componentElement_delete",
    )

    _invalidate_graph(data["owner"])
    return "المنت حذف شد."


@mcp.tool()
async def paste_element(
    source_element_id: str,
    parent_element_id: str,
    component_id: str,
    order_in_parent: int = 1,
):
    """
    **Copy** an element subtree and place it under a new parent (designer Copy → Paste).

    Duplicates `source_element_id` (and its descendants) under `parent_element_id`.
    The source element is unchanged.

    Before paste: hard `can_place` + FormLoader-ancestor gate (same as create).
    Returns the new root element GUID in `data.guid`.
    """
    if not source_element_id or not parent_element_id or not component_id:
        return _error_response(
            "source_element_id, parent_element_id and component_id are required"
        )

    try:
        parent_data = await _get_element_data(parent_element_id)
        owner = parent_data["owner"]
        if str(owner) != str(component_id):
            return _error_response(
                "parent_element_id must belong to the same component as component_id"
            )
        source_data = await _get_element_data(source_element_id)
        source_type = (source_data.get("info") or {}).get("controlType")
        parent_type = (parent_data.get("info") or {}).get("controlType")
    except Exception as e:
        return _error_response(str(e))

    placement_err = await _reject_invalid_placement(
        child_element_type=source_type or "",
        parent_element_id=parent_element_id,
        parent_element_type=parent_type,
    )
    if placement_err:
        return placement_err

    result = await _call_upstream(
        tool_name="componentElement_paste",
        payload={
            "elementId": str(source_element_id),
            "ownerComponentID": str(component_id),
            "parentElementId": str(parent_element_id),
            "orderInParent": order_in_parent,
        },
    )
    if not result.get("success"):
        return result

    created = unwrap_upstream_record(result)
    _invalidate_graph(component_id)
    return {
        "success": True,
        "data": created,
        "guid": created.get("guid"),
    }


@mcp.tool()
async def move_element(
    element_id: str,
    new_parent_id: str,
    order_in_parent: int = 1,
):
    """
    **Move** (cut) an element to a new parent (designer Cut → Paste).

    Reparents `element_id` under `new_parent_id` without duplicating.
    Cannot move an element into its own descendant.

    Before move: hard `can_place` + FormLoader-ancestor gate (same as create).
    """
    if not element_id or not new_parent_id:
        return _error_response("element_id and new_parent_id are required")
    if str(element_id) == str(new_parent_id):
        return _error_response("element_id and new_parent_id must differ")

    try:
        element_data = await _get_element_data(element_id)
        owner = element_data["owner"]
        child_type = (element_data.get("info") or {}).get("controlType")
        new_parent_data = await _get_element_data(new_parent_id)
        new_parent_type = (new_parent_data.get("info") or {}).get("controlType")
    except Exception as e:
        return _error_response(str(e))

    placement_err = await _reject_invalid_placement(
        child_element_type=child_type or "",
        parent_element_id=new_parent_id,
        parent_element_type=new_parent_type,
    )
    if placement_err:
        return placement_err

    result = await _call_upstream(
        tool_name="componentElementParent_update",
        payload={
            "componentElementId": str(element_id),
            "newParentId": str(new_parent_id),
            "newOrderInParent": order_in_parent,
        },
    )
    if not result.get("success"):
        return result

    _invalidate_graph(owner)
    moved = unwrap_upstream_record(result)
    return {"success": True, "data": moved}


@mcp.tool()
async def connect_element_data_source_to_property(element_guid: str, propertyId: str):
    """
    Bind an element's dataSource (registry) to a component input property.

    Check `get_elementType_data(elementType, "dataSource")` — only call when
    `dataSource.supported` is true.

    Upstream: `ComponentElementSetValue_update` with setValueModel=ComponentParameter.
    """
    return await _connect_element_data_source(
        element_guid, "COMPONENT_PARAMETER", propertyId
    )


@mcp.tool()
async def connect_element_data_source_to_state(element_guid: str, stateId: str):
    """
    Bind an element's dataSource to a component state.

    Check registry `dataSource.supported` first.
    Upstream: setValueModel=ComponentState.
    """
    return await _connect_element_data_source(element_guid, "COMPONENT_STATE", stateId)


@mcp.tool()
async def connect_element_data_source_to_constant(element_guid: str, value: str):
    """
    Bind an element's dataSource to a fixed constant value.

    Check registry `dataSource.supported` first.
    Upstream: setValueModel=Constant (`setValueText`).
    The value is treated as a **string literal** in generated code
    (e.g. ``true`` → ``'true'``). For raw code use
    ``connect_element_data_source_to_program_assistant``.
    """
    return await _connect_element_data_source(element_guid, "CONSTANT", value)


@mcp.tool()
async def connect_element_data_source_to_program_assistant(
    element_guid: str, code: str
):
    """
    Bind an element's dataSource via **Program Assistant** (raw code).

    Check registry `dataSource.supported` first.
    Upstream: setValueModel=Formula (`setValueText` = ``code``).
    Unlike ``connect_element_data_source_to_constant``, the value is embedded
    **as code**, not as a string literal:
      - constant ``true`` → ``'true'`` (string)
      - program assistant ``true`` → ``true`` (boolean)

    **Prefer wizard tools** when they fit:
      ``_to_state``, ``_to_property``, ``_to_constant``, ``_to_api``.
    Program Assistant can encode the same ideas in free-form code, but that
    **leaves the designer wizard** — use it only for special cases.

    dataSource is still **initial/default value** only (`defaultValue`), not live
    controlled ``value``.
    """
    return await _connect_element_data_source(element_guid, "FORMULA", code)


async def _resolve_component_api_binding(component_api_id: str) -> tuple[str, str]:
    """Return (runQueryId, remoteApiId) for a component-level API binding."""
    result = await _call_upstream(
        tool_name="runQuery_get",
        payload={"guid": str(component_api_id)},
    )
    if not result.get("success"):
        raise RuntimeError(result.get("error") or "get_run_query failed")
    record = unwrap_upstream_record(result)
    remote_api_id = record.get("remoteApiId")
    if not remote_api_id:
        raise RuntimeError(
            "componentApiId is not a RemoteApi component binding. "
            "Attach the API first with add_api_to_component."
        )
    return str(component_api_id), str(remote_api_id)


@mcp.tool()
async def connect_element_data_source_to_api(
    element_guid: str,
    componentApiId: str,
    apiParameterId: str,
):
    """
    Bind an element's dataSource to an API output parameter.

    Use `componentApiId` from `list_component_api_services` / `add_api_to_component`
    (not app-level `apiId`). The API must already be attached to the component.

    Discover output parameters: `get_component_api_service(componentApiId)` →
    `remoteApiId`, then `get_api_parameter_list(remoteApiId, parameterKind="Output")`.

    Check registry `dataSource.supported` first.
    Upstream: setValueModel=RemoteApiOperation (`setValueRunQueryId` + `remoteApiId`).
    """
    if not element_guid or not componentApiId or not apiParameterId:
        return _error_response(
            "element_guid, componentApiId and apiParameterId are required"
        )

    try:
        run_query_id, remote_api_id = await _resolve_component_api_binding(
            componentApiId
        )
        owner = (await _get_element_data(element_guid))["owner"]

        mcp_input: dict[str, Any] = {
            "guid": str(element_guid),
            "ownerComponentID": owner,
            "setValueModel": "REMOTE_API_OPERATION",
            "setValueRunQueryId": run_query_id,
            "remoteApiId": remote_api_id,
            "setValueRemoteApiParameterId": apiParameterId,
        }

        await _call_upstream(
            payload=mcp_input,
            tool_name="ComponentElementSetValue_update",
        )

        _invalidate_graph(owner)
        return {"success": True}

    except Exception as e:
        return _error_response(str(e))


@mcp.tool()
async def connect_element_data_source_to_app_store(
    element_guid: str,
    appStoreId: str,
    appStorePropertyId: str,
    displayPropertyId: str | None = None,
    propertyExpression: str | None = None,
    displayPropertyExpression: str | None = None,
):
    """
    Bind an element's dataSource to a Public Data (App Store) property.

    Check registry `dataSource.supported` first.
    Upstream: setValueModel=AppStore with setValueAppStoreId /
    setValueAppStorePropertyId (optional display property + expressions).

    Resolve GUIDs via ``list_app_stores`` / ``list_app_store_properties`` on
    app-store-server.
    """
    if not element_guid or not appStoreId or not appStorePropertyId:
        return _error_response(
            "element_guid, appStoreId and appStorePropertyId are required"
        )

    try:
        owner = (await _get_element_data(element_guid))["owner"]

        mcp_input: dict[str, Any] = {
            "guid": str(element_guid),
            "ownerComponentID": owner,
            "setValueModel": "APP_STORE",
            "setValueAppStoreId": appStoreId,
            "setValueAppStorePropertyId": appStorePropertyId,
        }
        if displayPropertyId is not None:
            mcp_input["setValueAppStoreDisplayPropertyId"] = displayPropertyId
        if propertyExpression is not None or displayPropertyExpression is not None:
            mcp_input["setValueText"] = json.dumps(
                {
                    "setValueAppStorePropertyExpression": propertyExpression,
                    "setValueAppStoreDisplayPropertyExpression": displayPropertyExpression,
                },
                ensure_ascii=False,
            )

        await _call_upstream(
            payload=mcp_input,
            tool_name="ComponentElementSetValue_update",
        )

        _invalidate_graph(owner)
        return {"success": True}

    except Exception as e:
        return _error_response(str(e))


async def _connect_element_data_source(
    element_guid: str,
    data_type: Literal[
        "COMPONENT_PARAMETER", "COMPONENT_STATE", "CONSTANT", "FORMULA"
    ],
    data_source_id: str,
):
    if not element_guid or not data_source_id:
        return _error_response("element_guid and data_source_id are required")

    try:
        owner = (await _get_element_data(element_guid))["owner"]

        mcp_input: dict[str, Any] = {
            "guid": str(element_guid),
            "ownerComponentID": owner,
            "setValueModel": data_type,
        }
        if data_type == "COMPONENT_PARAMETER":
            mcp_input["setValueParameterId"] = data_source_id
        elif data_type == "COMPONENT_STATE":
            mcp_input["setValueStateId"] = data_source_id
        else:
            # Constant and Formula both store the payload in setValueText
            mcp_input["setValueText"] = data_source_id

        await _call_upstream(
            payload=mcp_input,
            tool_name="ComponentElementSetValue_update",
        )

        _invalidate_graph(owner)
        return {"success": True}

    except Exception as e:
        return _error_response(str(e))


# Upstream listValueModel values (already SCREAMING at call sites)
_LIST_VALUE_MODELS = frozenset(
    {
        "COMPONENT_PARAMETER",
        "COMPONENT_STATE",
        "CONSTANT",
        "FORMULA",
        "REMOTE_API_OPERATION",
        "APP_STORE",
    }
)


def _list_value_state_constant(
    value_field_english_name: str,
    label_field_english_name: str,
) -> str:
    return json.dumps(
        {
            "listValueStatePropertyEnglishName": value_field_english_name,
            "listValueStateDisplayPropertyEnglishName": label_field_english_name,
        },
        ensure_ascii=False,
    )


@mcp.tool()
async def connect_element_data_list_to_state(
    element_guid: str,
    stateId: str,
    valueFieldEnglishName: str,
    labelFieldEnglishName: str,
):
    """
    Bind an element's dataList to a component state.

    The state must hold a **list of objects** (array). Map object fields by
    their English names:
      - valueFieldEnglishName → id/value field (`listValueStatePropertyEnglishName`)
      - labelFieldEnglishName → display field (`listValueStateDisplayPropertyEnglishName`)

    Upstream sets listValueModel=COMPONENT_STATE, listValueStateId, and
    listValueConstant JSON (see designer DataList → component state).

    Check registry `dataList.supported` first.
    """
    if (
        not element_guid
        or not stateId
        or not valueFieldEnglishName
        or not labelFieldEnglishName
    ):
        return _error_response(
            "element_guid, stateId, valueFieldEnglishName and "
            "labelFieldEnglishName are required"
        )

    return await _connect_element_data_list(
        element_guid,
        "COMPONENT_STATE",
        listValueStateId=stateId,
        listValueConstant=_list_value_state_constant(
            valueFieldEnglishName, labelFieldEnglishName
        ),
    )


@mcp.tool()
async def connect_element_data_list_to_constant(element_guid: str, value: str):
    """
    Bind an element's dataList to a JSON constant (options/items array).

    Example constant for dropdown options:
    `[{"id":"1","label":"One"},{"id":"2","label":"Two"}]`

    Check registry `dataList.supported` first.
    Upstream: listValueModel=CONSTANT (`listValueConstant`).
    The value is a **static JSON constant**. For raw code that evaluates to a
    list use ``connect_element_data_list_to_program_assistant``.
    """
    return await _connect_element_data_list(
        element_guid, "CONSTANT", listValueConstant=value
    )


@mcp.tool()
async def connect_element_data_list_to_program_assistant(
    element_guid: str, code: str
):
    """
    Bind an element's dataList via **Program Assistant** (raw code).

    Check registry `dataList.supported` first.
    Upstream: listValueModel=FORMULA (`listValueConstant` = ``code``).
    Unlike ``connect_element_data_list_to_constant``, ``code`` is embedded
    **as code** that should evaluate to the options/items list — not as a
    static JSON string constant.

    **Prefer wizard tools** when they fit:
      ``_to_state``, ``_to_constant``, ``_to_api``.
    Program Assistant can encode the same ideas in free-form code, but that
    **leaves the designer wizard** — use it only for special cases.
    """
    if not element_guid or code is None:
        return _error_response("element_guid and code are required")
    return await _connect_element_data_list(
        element_guid, "FORMULA", listValueConstant=code
    )


@mcp.tool()
async def connect_element_data_list_to_api(
    element_guid: str,
    componentApiId: str,
    listParameterId: str,
    valueParameterId: str,
    labelParameterId: str,
):
    """
    Bind an element's dataList to API OUTPUT parameters.

    Use `componentApiId` from `list_component_api_services` / `add_api_to_component`
    (not app-level `apiId`). The API must already be attached to the component.

    The API list source is a **list/array OUTPUT parameter** on the app API:
      - listParameterId → listValueListRemoteApiParameterId (the array/list field)
      - valueParameterId → listValueRemoteApiParameterId (child field: id/value)
      - labelParameterId → listValueDisplayRemoteApiParameterId (child field: label)

    `valueParameterId` and `labelParameterId` must be parameters **inside**
    the object items of `listParameterId` (same as designer DataList → API).

    Discover output parameters: `get_component_api_service(componentApiId)` →
    `remoteApiId`, then `get_api_parameter_list(remoteApiId, parameterKind="Output")`.

    Check registry `dataList.supported` first.
    Upstream: listValueModel=REMOTE_API_OPERATION (`listValueRunQueryId` + `remoteApiId`).
    """
    if (
        not element_guid
        or not componentApiId
        or not listParameterId
        or not valueParameterId
        or not labelParameterId
    ):
        return _error_response(
            "element_guid, componentApiId, listParameterId, valueParameterId and "
            "labelParameterId are required"
        )

    try:
        run_query_id, remote_api_id = await _resolve_component_api_binding(
            componentApiId
        )
    except Exception as e:
        return _error_response(str(e))

    fields: dict[str, Any] = {
        "listValueRunQueryId": run_query_id,
        "remoteApiId": remote_api_id,
        "listValueListRemoteApiParameterId": listParameterId,
        "listValueRemoteApiParameterId": valueParameterId,
        "listValueDisplayRemoteApiParameterId": labelParameterId,
    }

    return await _connect_element_data_list(
        element_guid, "REMOTE_API_OPERATION", **fields
    )


@mcp.tool()
async def connect_element_data_list_to_app_store(
    element_guid: str,
    appStoreId: str,
    appStorePropertyId: str,
    propertyExpression: str | None = None,
):
    """
    Bind an element's dataList to a Public Data (App Store) property.

    The App Store property should hold a list/array of options.
    Check registry `dataList.supported` first.

    Upstream: listValueModel=APP_STORE with listValueAppStoreId /
    listValueAppStorePropertyId. Optional ``propertyExpression`` maps to
    ``listValueConstant`` (designer APP_STORE_PROP_EXPRESSION).

    Resolve GUIDs via ``list_app_stores`` / ``list_app_store_properties``.
    """
    if not element_guid or not appStoreId or not appStorePropertyId:
        return _error_response(
            "element_guid, appStoreId and appStorePropertyId are required"
        )

    fields: dict[str, Any] = {
        "listValueAppStoreId": appStoreId,
        "listValueAppStorePropertyId": appStorePropertyId,
    }
    if propertyExpression is not None:
        fields["listValueConstant"] = propertyExpression

    return await _connect_element_data_list(element_guid, "APP_STORE", **fields)


async def _connect_element_data_list(
    element_guid: str,
    list_value_model: Literal[
        "COMPONENT_PARAMETER",
        "COMPONENT_STATE",
        "CONSTANT",
        "FORMULA",
        "REMOTE_API_OPERATION",
        "APP_STORE",
    ],
    **fields: Any,
):
    if not element_guid:
        return _error_response("element_guid is required")

    try:
        owner = (await _get_element_data(element_guid))["owner"]

        upstream_model = list_value_model
        if upstream_model not in _LIST_VALUE_MODELS:
            return _error_response(f"Unsupported listValueModel: {list_value_model!r}")

        mcp_input: dict[str, Any] = {
            "guid": str(element_guid),
            "ownerComponentID": owner,
            "listValueModel": upstream_model,
            "listValueRunQueryId": None,
            "listValueDisplayDtoPropertyId": None,
            "listValueCategoryDtoPropertyId": None,
            "listValueDtoPropertyId": None,
            "listValueUrlDtoPropertyId": None,
            "listValueUrlTypeDtoPropertyId": None,
            "listValueIconDtoPropertyId": None,
            "listValueIconType": None,
            "listValueEnumId": None,
            "remoteApiId": None,
            "listValueAppStoreId": None,
            "listValueAppStorePropertyId": None,
        }
        mcp_input.update(fields)

        await _call_upstream(
            payload=mcp_input,
            tool_name="ComponentElementListValue_update",
        )

        _invalidate_graph(owner)
        return {"success": True}

    except Exception as e:
        return _error_response(str(e))


# =========================================================
# ------------ Dynamic attribute bindings -----------------
# =========================================================


async def _find_dynamic_attr_binding(
    element_guid: str,
    dynamic_parameter: str,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Return (existing row, error) for element + dynamicParameter."""
    result = await _call_upstream(
        tool_name="componentElementRelatedComponentValue_list",
        payload={
            "componentElementId": str(element_guid),
            "dynamicParameter": str(dynamic_parameter),
        },
    )
    if not result.get("success"):
        return None, result

    items = unwrap_upstream_list_items(unwrap_upstream_data(result))
    for row in items:
        if str(row.get("dynamicParameter") or "") == str(dynamic_parameter):
            return row, None
    return None, None


async def _submit_dynamic_attr_binding(
    element_guid: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Create or update dynamic attr binding (upsert by dynamicParameter)."""
    dynamic_parameter = payload.get("dynamicParameter")
    if not dynamic_parameter:
        return _error_response("dynamicParameter is required in payload")

    existing, list_error = await _find_dynamic_attr_binding(
        element_guid, str(dynamic_parameter)
    )
    if list_error:
        return list_error

    existing_guid = existing.get("guid") if isinstance(existing, dict) else None

    if existing_guid:
        try:
            owner = (await _get_element_data(element_guid))["owner"]
        except Exception as e:
            return _error_response(str(e))

        update_payload = {
            k: v for k, v in payload.items() if k != "componentElementId"
        }
        update_payload["guid"] = str(existing_guid)
        update_payload["componentGuid"] = str(owner)

        result = await _call_upstream(
            payload=update_payload,
            tool_name="componentElementRelatedComponentValue_update",
        )
        operation = "update"
    else:
        result = await _call_upstream(
            payload=payload,
            tool_name="componentElementRelatedComponentValue_create",
        )
        operation = "create"

    if not result.get("success"):
        return result

    try:
        owner = (await _get_element_data(element_guid))["owner"]
        _invalidate_graph(owner)
    except Exception:
        pass

    return {
        "success": True,
        "operation": operation,
        "relatedComponentValueGuid": str(existing_guid) if existing_guid else None,
    }


@mcp.tool()
async def connect_element_dynamic_attr_to_state(
    element_guid: str,
    dynamicParameter: str,
    stateId: str,
    propertyKey: str | None = None,
):
    """
    Bind a dynamic_attrs property to a component state.

    `dynamicParameter` must be a name from `dynamic_attrs` for the elementType.
    Do not use `update_element_attrs` for dynamic attributes.

    Optional `propertyKey` → `parameterValue` — nested field key inside the state
    object (e.g. "name", "lastname"), not a GUID.

    Upstream: parameterType=State, inputComponentStateId=stateId.
    Creates a new row or updates an existing one for the same dynamicParameter.
    """
    if not element_guid or not dynamicParameter or not stateId:
        return _error_response(
            "element_guid, dynamicParameter and stateId are required"
        )
    try:
        payload: dict[str, Any] = {
            "componentElementId": element_guid,
            "dynamicParameter": dynamicParameter,
            "parameterType": "STATE",
            "parameterUsage": "ATTRIBUTE",
            "useParameterKind": "COMPONENT_ELEMENT",
            "inputComponentStateId": stateId,
        }
        if propertyKey:
            payload["parameterValue"] = propertyKey
        return await _submit_dynamic_attr_binding(element_guid, payload)
    except Exception as e:
        return _error_response(str(e))


@mcp.tool()
async def connect_element_dynamic_attr_to_property(
    element_guid: str,
    dynamicParameter: str,
    propertyId: str,
    propertyKey: str | None = None,
):
    """
    Bind a dynamic_attrs property to a component input property.

    `dynamicParameter` must be listed in registry `dynamic_attrs`.

    Optional `propertyKey` → `parameterValue` — nested field key on an object/array
    property (e.g. "name", "lastname"), not a GUID.

    Upstream: parameterType=Prop, inputComponentPropertyId=propertyId.
    Creates a new row or updates an existing one for the same dynamicParameter.
    """
    if not element_guid or not dynamicParameter or not propertyId:
        return _error_response(
            "element_guid, dynamicParameter and propertyId are required"
        )
    try:
        payload: dict[str, Any] = {
            "componentElementId": element_guid,
            "dynamicParameter": dynamicParameter,
            "parameterType": "PROP",
            "parameterUsage": "ATTRIBUTE",
            "useParameterKind": "COMPONENT_ELEMENT",
            "inputComponentPropertyId": propertyId,
        }
        if propertyKey:
            payload["parameterValue"] = propertyKey
        return await _submit_dynamic_attr_binding(element_guid, payload)
    except Exception as e:
        return _error_response(str(e))


@mcp.tool()
async def connect_element_dynamic_attr_to_form(
    element_guid: str,
    dynamicParameter: str,
    formLoaderId: str,
    formElementId: str,
):
    """
    Bind a dynamic_attrs property to a field inside a loaded form.

    `dynamicParameter` must be listed in registry `dynamic_attrs`.

    Upstream: parameterType=Form with both:
      - inputFormId — FormLoader element guid (form container)
      - inputFormElementId — target field guid inside that form
    Creates a new row or updates an existing one for the same dynamicParameter.
    """
    if not element_guid or not dynamicParameter or not formLoaderId or not formElementId:
        return _error_response(
            "element_guid, dynamicParameter, formLoaderId and formElementId are required"
        )
    try:
        return await _submit_dynamic_attr_binding(
            element_guid,
            {
                "componentElementId": element_guid,
                "dynamicParameter": dynamicParameter,
                "parameterType": "FORM",
                "parameterUsage": "ATTRIBUTE",
                "useParameterKind": "COMPONENT_ELEMENT",
                "inputFormId": formLoaderId,
                "inputFormElementId": formElementId,
            },
        )
    except Exception as e:
        return _error_response(str(e))


@mcp.tool()
async def connect_element_dynamic_attr_to_constant(
    element_guid: str,
    dynamicParameter: str,
    value: str,
):
    """
    Bind a dynamic_attrs property to a static string value.

    `dynamicParameter` must be listed in registry `dynamic_attrs`.

    Upstream: parameterType=StaticValue, parameterValue=value.
    The value is treated as a **string literal** in generated code
    (e.g. ``true`` → ``'true'``). For raw code use
    ``connect_element_dynamic_attr_to_program_assistant``.

    Creates a new row or updates an existing one for the same dynamicParameter.
    """
    if not element_guid or not dynamicParameter or not value:
        return _error_response(
            "element_guid, dynamicParameter and value are required"
        )
    try:
        return await _submit_dynamic_attr_binding(
            element_guid,
            {
                "componentElementId": element_guid,
                "dynamicParameter": dynamicParameter,
                "parameterType": "STATIC_VALUE",
                "parameterUsage": "ATTRIBUTE",
                "useParameterKind": "COMPONENT_ELEMENT",
                "parameterValue": value,
            },
        )
    except Exception as e:
        return _error_response(str(e))


@mcp.tool()
async def connect_element_dynamic_attr_to_program_assistant(
    element_guid: str,
    dynamicParameter: str,
    code: str,
):
    """
    Bind a dynamic_attrs property via **Program Assistant** (raw code).

    `dynamicParameter` must be listed in registry `dynamic_attrs`.

    Upstream: ``parameterType=Formula``, ``parameterValue`` = ``code``.
    Unlike ``connect_element_dynamic_attr_to_constant``, the value is embedded
    **as code**, not as a string literal:
      - constant ``true`` → ``'true'`` (string)
      - program assistant ``true`` → ``true`` (boolean)

    **Prefer wizard tools** when they fit:
      ``_to_state``, ``_to_property``, ``_to_form``, ``_to_constant``.
    Program Assistant can encode the same ideas in free-form code, but that
    **leaves the designer wizard** — use it only for special cases.

    Creates a new row or updates an existing one for the same dynamicParameter.
    """
    if not element_guid or not dynamicParameter or code is None:
        return _error_response(
            "element_guid, dynamicParameter and code are required"
        )
    try:
        return await _submit_dynamic_attr_binding(
            element_guid,
            {
                "componentElementId": element_guid,
                "dynamicParameter": dynamicParameter,
                "parameterType": "FORMULA",
                "parameterUsage": "ATTRIBUTE",
                "useParameterKind": "COMPONENT_ELEMENT",
                "parameterValue": code,
            },
        )
    except Exception as e:
        return _error_response(str(e))


@mcp.tool()
async def connect_element_dynamic_attr_to_app_store(
    element_guid: str,
    dynamicParameter: str,
    appStoreId: str,
    appStorePropertyId: str,
    propertyKey: str | None = None,
):
    """
    Bind a dynamic_attrs property to a Public Data (App Store) property.

    `dynamicParameter` must be listed in registry `dynamic_attrs`.

    Upstream: parameterType=AppStore, inputAppStoreId / inputAppStorePropertyId.
    Optional `propertyKey` → `parameterValue` (nested expression key).

    Resolve GUIDs via ``list_app_stores`` / ``list_app_store_properties``.
    Creates a new row or updates an existing one for the same dynamicParameter.
    """
    if (
        not element_guid
        or not dynamicParameter
        or not appStoreId
        or not appStorePropertyId
    ):
        return _error_response(
            "element_guid, dynamicParameter, appStoreId and "
            "appStorePropertyId are required"
        )
    try:
        payload: dict[str, Any] = {
            "componentElementId": element_guid,
            "dynamicParameter": dynamicParameter,
            "parameterType": "APP_STORE",
            "parameterUsage": "ATTRIBUTE",
            "useParameterKind": "COMPONENT_ELEMENT",
            "inputAppStoreId": appStoreId,
            "inputAppStorePropertyId": appStorePropertyId,
        }
        if propertyKey:
            payload["parameterValue"] = propertyKey
        return await _submit_dynamic_attr_binding(element_guid, payload)
    except Exception as e:
        return _error_response(str(e))


# =========================================================
# ------------ Visibility / Enability (advanced) ----------
# =========================================================


def _advanced_visibility_payload(
    *,
    component_id: str,
    element_guid: str,
    visibility_value_action: Literal["VISIBLE", "NONVISIBLE"],
) -> dict[str, Any]:
    return {
        "ownerComponentID": str(component_id),
        "guid": str(element_guid),
        "visibilityValue": CONDITION_VALUE_CONDITIONAL,
        "visibilityValueModel": ADVANCED_CONDITION_MODEL,
        "visibilityValueAction": visibility_value_action,
        "visibilityValueCondition": None,
        "visibilityValueCompElementId": None,
        "visibilityValueDtoPropertyId": None,
        "visibilityValueFormElementId": None,
        "visibilityValuePropertyId": None,
        "visibilityValueRunQueryId": None,
        "visibilityValueRunQueryOutputUsage": None,
        "visibilityValueStateId": None,
        "visibilityValuePermissionId": None,
        "visibilityValueRemoteApiParameterId": None,
        "remoteApiId": None,
    }


def _advanced_enability_payload(
    *,
    component_id: str,
    element_guid: str,
    enability_value_action: Literal["ENABALE", "DISABLE"],
) -> dict[str, Any]:
    return {
        "ownerComponentID": str(component_id),
        "guid": str(element_guid),
        "enabilityValue": CONDITION_VALUE_CONDITIONAL,
        "enabilityValueModel": ADVANCED_CONDITION_MODEL,
        "enabilityValueAction": enability_value_action,
        "enabilityValueCondition": None,
        "enabilityValueCompElementId": None,
        "enabilityValueDtoPropertyId": None,
        "enabilityValueFormElementId": None,
        "enabilityValuePropertyId": None,
        "enabilityValueRunQueryId": None,
        "enabilityValueRunQueryOutputUsage": None,
        "enabilityValueStateId": None,
        "enabilityValuePermissionId": None,
        "enabilityValueRemoteApiParameterId": None,
        "remoteApiId": None,
    }


@mcp.tool()
async def set_element_visibility_advanced_mode(
    component_id: str,
    element_guid: str,
    visibility_value_action: Literal["VISIBLE", "NONVISIBLE"] = "VISIBLE",
):
    """
    Bind element visibility to AdvancedCondition (update_component_element_visibility_value).

    Run **after** set_element_condition_json with eventType=Visibility.
    Sets visibilityValue=Conditional and visibilityValueModel=AdvancedCondition.

    Parameters:
      - component_id (required): owner component GUID.
      - element_guid (required): element GUID.
      - visibility_value_action (optional): Visible when condition is true (default).
    """
    payload = to_mcp_visibility_payload(
        _advanced_visibility_payload(
            component_id=component_id,
            element_guid=element_guid,
            visibility_value_action=visibility_value_action,
        )
    )
    result = await _call_upstream(
        tool_name="ComponentElementVisibilityValue_update",
        payload=payload,
    )
    if not result.get("success"):
        return result
    return {
        "success": True,
        "componentId": component_id,
        "elementGuid": element_guid,
        "visibilityValue": CONDITION_VALUE_CONDITIONAL,
        "visibilityValueModel": ADVANCED_CONDITION_MODEL,
        "visibilityValueAction": visibility_value_action,
    }


@mcp.tool()
async def set_element_enability_advanced_mode(
    component_id: str,
    element_guid: str,
    enability_value_action: Literal["ENABALE", "DISABLE"] = "DISABLE",
):
    """
    Bind element enability to AdvancedCondition (update_component_element_enability_value).

    Run **after** set_element_condition_json with eventType=Enability.
    Sets enabilityValue=Conditional and enabilityValueModel=AdvancedCondition.

    Parameters:
      - component_id (required): owner component GUID.
      - element_guid (required): element GUID.
      - enability_value_action (optional): Disable when condition is true (default).
    """
    payload = to_mcp_enability_payload(
        _advanced_enability_payload(
            component_id=component_id,
            element_guid=element_guid,
            enability_value_action=enability_value_action,
        )
    )
    result = await _call_upstream(
        tool_name="ComponentElementEnabilityValue_update",
        payload=payload,
    )
    if not result.get("success"):
        return result
    return {
        "success": True,
        "componentId": component_id,
        "elementGuid": element_guid,
        "enabilityValue": CONDITION_VALUE_CONDITIONAL,
        "enabilityValueModel": ADVANCED_CONDITION_MODEL,
        "enabilityValueAction": enability_value_action,
    }


@mcp.tool()
async def set_element_design_system_component(
    element_guid: str,
    designSystemComponentGuid: str,
):
    """
    Assign a Design System element variant onto a canvas element.

    Upstream: ``componentElementDesignSystem_update``.
    Resolve ``designSystemComponentGuid`` via ``list_design_system_components``
    on design-system-server (read-only from Component Design).

    When a variant is assigned, local style/attrs for that element are locked
    to the Design System variant — prefer editing the variant, not
    ``update_element_style``.

    To remove an assignment use ``clear_element_design_system_component``.
    """
    if not element_guid:
        return _error_response("element_guid is required")
    if not designSystemComponentGuid:
        return _error_response(
            "designSystemComponentGuid is required; "
            "use clear_element_design_system_component to remove an assignment"
        )
    try:
        owner = (await _get_element_data(element_guid))["owner"]
        await _call_upstream(
            payload={
                "guid": str(element_guid),
                "ownerComponentID": owner,
                "designSystemComponentGuid": designSystemComponentGuid,
            },
            tool_name="componentElementDesignSystem_update",
        )
        _invalidate_graph(owner)
        return {"success": True}
    except Exception as e:
        return _error_response(str(e))


@mcp.tool()
async def clear_element_design_system_component(element_guid: str):
    """
    Clear the Design System variant assignment from a canvas element.

    Upstream: ``componentElementDesignSystem_update`` with
    ``designSystemComponentGuid=null``.
    """
    if not element_guid:
        return _error_response("element_guid is required")
    try:
        owner = (await _get_element_data(element_guid))["owner"]
        await _call_upstream(
            payload={
                "guid": str(element_guid),
                "ownerComponentID": owner,
                "designSystemComponentGuid": None,
            },
            tool_name="componentElementDesignSystem_update",
        )
        _invalidate_graph(owner)
        return {"success": True}
    except Exception as e:
        return _error_response(str(e))
