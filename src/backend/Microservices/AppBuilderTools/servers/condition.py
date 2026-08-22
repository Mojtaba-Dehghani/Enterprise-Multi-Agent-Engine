"""Condition MCP — Condition field records + ComponentCondition JsonLogic.

Mount: /condition/mcp

Advanced visibility/enability on elements uses three steps (product order):
  1. create_condition_field_from_state | _from_property | _from_api | _from_form | _from_program_assistant | _from_app_store — one record per operand
  2. set_element_condition_json (set_component_condition) — JsonLogic referencing those guids in `var`
  3. Element-server: set_element_visibility_advanced_mode / set_element_enability_advanced_mode

conditionJson is JsonLogic (react-awesome-query-builder jsonLogicFormat), NOT a UI tree.
Each `var` holds a JSON string: {"conditionValueType","guid","label"} from step 1.
"""
from __future__ import annotations

import json
from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

import settings
from core.upstream import call_upstream as _call_upstream
from core.upstream import unwrap_upstream_data, unwrap_upstream_list_items
from data.advanced_condition import (
    ADVANCED_CONDITION_MODEL,
    CONDITION_JSON_LOGIC_EXAMPLE,
    CONDITION_MODEL_APP_STORE,
    CONDITION_MODEL_COMPONENT_PROPERTY,
    CONDITION_MODEL_COMPONENT_STATE,
    CONDITION_MODEL_FORM_CONTROL,
    CONDITION_MODEL_FORMULA,
    CONDITION_MODEL_REMOTE_API_OPERATION,
    CONDITION_VALUE_CONDITIONAL,
    CONDITION_VALUE_TYPES,
    ELEMENT_ADVANCED_CONDITION_EVENT_TYPES,
    build_condition_var_reference,
    normalize_condition_json,
    to_mcp_condition_payload,
    to_mcp_set_component_condition_payload,
)

mcp = FastMCP(
    settings.CONDITION_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

ConditionValueType = Literal["BOOLEAN", "NUMBER", "TEXT", "LIST"]

ElementConditionEventType = Literal[
    "VISIBILITY",
    "ENABILITY",
    "REQUIRED",
    "MIN",
    "MAX",
    "MIN_LENGTH",
    "MAX_LENGTH",
    "PATTERN",
    "STYLE_CONDITION",
    "RELATED_COMPONENTVALUE",
]


# =========================================================
# ------------------------ Contract -----------------------
# =========================================================


@mcp.tool()
async def get_condition_contract():
    """
    Product contract for advanced conditions: workflow, JsonLogic shape, var references.

    Read-only. Use before create_condition_field_from_* + set_element_condition_json.
    Element visibility/enability mode is set separately on element-server (step 3).
    """
    return {
        "success": True,
        "workflow": [
            "1. create_condition_field_from_state | _from_property | _from_api | _from_form | _from_program_assistant | _from_app_store per operand (returns condition guid)",
            "2. build JsonLogic conditionJson with var references to those guids",
            "3. set_element_condition_json (eventType e.g. Visibility)",
            "4. element-server: set_element_visibility_advanced_mode or set_element_enability_advanced_mode",
        ],
        "conditionFieldStorage": "tbl_Condition (create_condition / update_condition)",
        "conditionJsonStorage": "tbl_ComponentCondition.conditionJson (set_component_condition)",
        "conditionJsonFormat": "JsonLogic object serialized to string",
        "varReferenceShape": {
            "conditionValueType": list(CONDITION_VALUE_TYPES),
            "guid": "guid returned from create_condition_field_from_*",
            "label": "display label for the operand",
        },
        "varReferenceExample": build_condition_var_reference(
            guid="2dcb345d-e575-f111-b8a5-00505699d692",
            label="example",
            condition_value_type="TEXT",
        ),
        "conditionJsonLogicExample": CONDITION_JSON_LOGIC_EXAMPLE,
        "elementEventTypes": list(ELEMENT_ADVANCED_CONDITION_EVENT_TYPES),
        "advancedModeModel": ADVANCED_CONDITION_MODEL,
        "jsonLogicOperators": [
            "and",
            "or",
            "==",
            "!=",
            "<",
            ">",
            "<=",
            ">=",
            "NOT_EXIST",
            "NOT_EMPTY_LIST",
            "EMPTY_LIST",
            "in",
            "notIn",
        ],
    }


@mcp.tool()
async def build_condition_var(
    condition_guid: str,
    label: str,
    condition_value_type: ConditionValueType,
):
    """
    Build the JSON string used inside JsonLogic `var` for one condition field.

    Parameters:
      - condition_guid: guid from create_condition_field_from_*.
      - label: human-readable operand label (designer display).
      - condition_value_type: Boolean | Number | Text | List (MCP enum).

    Read-only helper — does not call upstream.
    """
    return {
        "success": True,
        "varReference": build_condition_var_reference(
            guid=condition_guid,
            label=label,
            condition_value_type=condition_value_type,
        ),
        "parsed": {
            "conditionValueType": condition_value_type,
            "guid": condition_guid,
            "label": label,
        },
    }


# =========================================================
# ------------------ Condition fields -------------------
# =========================================================


def _empty_condition_payload(component_id: str) -> dict[str, Any]:
    return {
        "componentId": str(component_id),
        "conditionValue": CONDITION_VALUE_CONDITIONAL,
        "conditionValueCompElementId": None,
        "conditionValueDtoPropertyId": None,
        "conditionValueFormElementId": None,
        "conditionValuePropertyId": None,
        "conditionValueRunQueryId": None,
        "conditionValueRunQueryOutputUsage": None,
        "conditionValueStateId": None,
        "conditionValueCondition": None,
        "conditionValueRemoteApiParameterId": None,
        "permissionId": None,
        "remoteApiId": None,
    }


async def _create_condition_field(
    *,
    payload: dict[str, Any],
    condition_value_type: ConditionValueType,
) -> dict[str, Any]:
    payload = to_mcp_condition_payload(
        {
            **payload,
            "conditionValueType": condition_value_type,
        }
    )
    return await _call_upstream(tool_name="condition_create", payload=payload)


@mcp.tool()
async def create_condition_field_from_state(
    component_id: str,
    state_id: str,
    condition_value_type: ConditionValueType = "TEXT",
    component_element_id: str | None = None,
    state_property_key: str | None = None,
):
    """
    Create one Condition operand bound to a component state (upstream create_condition).

    Upstream: conditionValueModel=ComponentState, conditionValueStateId=state_id.
    Optional state_property_key maps to conditionValueCondition — the field **key** inside
    the state object (e.g. "name", "lastname"), not a GUID.

    Returns condition **guid** for JsonLogic `var` (see build_condition_var).
    """
    if not component_id or not state_id:
        return {"success": False, "error": "component_id and state_id are required"}

    payload = {
        **_empty_condition_payload(component_id),
        "conditionValueModel": CONDITION_MODEL_COMPONENT_STATE,
        "conditionValueStateId": str(state_id),
    }
    if component_element_id:
        payload["componentElementId"] = str(component_element_id)
    if state_property_key:
        payload["conditionValueCondition"] = str(state_property_key)

    return await _create_condition_field(
        payload=payload,
        condition_value_type=condition_value_type,
    )


@mcp.tool()
async def create_condition_field_from_property(
    component_id: str,
    property_id: str,
    condition_value_type: ConditionValueType = "TEXT",
    component_element_id: str | None = None,
    property_field_key: str | None = None,
):
    """
    Create one Condition operand bound to a component input property (upstream create_condition).

    Upstream: conditionValueModel=ComponentProperty, conditionValuePropertyId=property_id.
    Optional property_field_key maps to conditionValueCondition — the nested field **key**
    on an object/array property (e.g. "name", "lastname"), not a GUID.

    Returns condition **guid** for JsonLogic `var` (see build_condition_var).
    """
    if not component_id or not property_id:
        return {"success": False, "error": "component_id and property_id are required"}

    payload = {
        **_empty_condition_payload(component_id),
        "conditionValueModel": CONDITION_MODEL_COMPONENT_PROPERTY,
        "conditionValuePropertyId": str(property_id),
    }
    if component_element_id:
        payload["componentElementId"] = str(component_element_id)
    if property_field_key:
        payload["conditionValueCondition"] = str(property_field_key)

    return await _create_condition_field(
        payload=payload,
        condition_value_type=condition_value_type,
    )


@mcp.tool()
async def create_condition_field_from_form(
    component_id: str,
    form_loader_id: str,
    form_field_element_id: str,
    condition_value_type: ConditionValueType = "TEXT",
    component_element_id: str | None = None,
):
    """
    Create one Condition operand bound to a FORM field inside a FormLoader (upstream create_condition).

    Upstream: conditionValueModel=FormControl.
    - form_loader_id → conditionValueFormElementId (FormLoader guid) — required
    - form_field_element_id → conditionValueCompElementId (FORM field element guid) — required

    Use this when the condition should read the current value from a form control
    managed by FormLoader / react-hook-form. Do **not** create mirrored component
    state + OnChange just for this condition — call this tool instead.

    Returns condition **guid** for JsonLogic `var` (see build_condition_var).
    """
    if not component_id or not form_loader_id or not form_field_element_id:
        return {
            "success": False,
            "error": (
                "component_id, form_loader_id and form_field_element_id are required"
            ),
        }

    payload: dict[str, Any] = {
        **_empty_condition_payload(component_id),
        "conditionValueModel": CONDITION_MODEL_FORM_CONTROL,
        "conditionValueFormElementId": str(form_loader_id),
        "conditionValueCompElementId": str(form_field_element_id),
    }
    if component_element_id:
        payload["componentElementId"] = str(component_element_id)

    return await _create_condition_field(
        payload=payload,
        condition_value_type=condition_value_type,
    )


@mcp.tool()
async def create_condition_field_from_api(
    component_id: str,
    component_api_id: str,
    parameter_api_id: str,
    condition_value_type: ConditionValueType = "TEXT",
    component_element_id: str | None = None,
):
    """
    Create one Condition operand bound to a component API output (upstream create_condition).

    Upstream: conditionValueModel=RemoteApiOperation.
    - component_api_id → conditionValueRunQueryId (run query on the component)
    - parameter_api_id → conditionValueRemoteApiParameterId (API output parameter)

    Resolve IDs with component-server `list_component_api_services` and
    api-server `get_api_parameter_list(apiId, parameterKind="Output")`.

    Returns condition **guid** for JsonLogic `var` (see build_condition_var).
    """
    if not component_id or not component_api_id or not parameter_api_id:
        return {
            "success": False,
            "error": "component_id, component_api_id and parameter_api_id are required",
        }

    payload: dict[str, Any] = {
        **_empty_condition_payload(component_id),
        "conditionValueModel": CONDITION_MODEL_REMOTE_API_OPERATION,
        "conditionValueRunQueryId": str(component_api_id),
        "conditionValueRemoteApiParameterId": str(parameter_api_id),
    }
    if component_element_id:
        payload["componentElementId"] = str(component_element_id)

    return await _create_condition_field(
        payload=payload,
        condition_value_type=condition_value_type,
    )


@mcp.tool()
async def create_condition_field_from_program_assistant(
    component_id: str,
    code: str,
    condition_value_type: ConditionValueType = "TEXT",
    component_element_id: str | None = None,
):
    """
    Create one Condition operand via **Program Assistant** (raw code / Formula).

    Upstream:
      - conditionValueModel=Formula (FORMULA)
      - conditionValueCondition=code  (e.g. ``state1``, or any expression)

    There is **no** Constant/Static operand tool for conditions — Program Assistant
    is the free-form code path. Prefer wizard tools when they fit:
      ``_from_state``, ``_from_property``, ``_from_form``, ``_from_api``.
    Program Assistant leaves the designer wizard — use only for special cases
    those tools cannot express.

    Returns condition **guid** for JsonLogic `var` (see build_condition_var).
    """
    if not component_id or code is None or str(code).strip() == "":
        return {
            "success": False,
            "error": "component_id and code are required",
        }

    payload: dict[str, Any] = {
        **_empty_condition_payload(component_id),
        "conditionValueModel": CONDITION_MODEL_FORMULA,
        "conditionValueCondition": str(code),
    }
    if component_element_id:
        payload["componentElementId"] = str(component_element_id)

    return await _create_condition_field(
        payload=payload,
        condition_value_type=condition_value_type,
    )


@mcp.tool()
async def create_condition_field_from_app_store(
    component_id: str,
    app_store_id: str,
    app_store_property_id: str,
    condition_value_type: ConditionValueType = "TEXT",
    component_element_id: str | None = None,
    property_expression: str | None = None,
):
    """
    Create one Condition operand bound to a Public Data (App Store) property.

    Upstream: conditionValueModel=AppStore,
      conditionAppStoreId / conditionAppStorePropertyId.
    Optional property_expression → conditionValueCondition (nested key /
    designer APP_STORE_PROP_EXPRESSION).

    Resolve GUIDs via ``list_app_stores`` / ``list_app_store_properties`` on
    app-store-server.

    Returns condition **guid** for JsonLogic `var` (see build_condition_var).
    """
    if not component_id or not app_store_id or not app_store_property_id:
        return {
            "success": False,
            "error": "component_id, app_store_id and app_store_property_id are required",
        }

    payload: dict[str, Any] = {
        **_empty_condition_payload(component_id),
        "conditionValueModel": CONDITION_MODEL_APP_STORE,
        "conditionAppStoreId": str(app_store_id),
        "conditionAppStorePropertyId": str(app_store_property_id),
    }
    if component_element_id:
        payload["componentElementId"] = str(component_element_id)
    if property_expression:
        payload["conditionValueCondition"] = str(property_expression)

    return await _create_condition_field(
        payload=payload,
        condition_value_type=condition_value_type,
    )


@mcp.tool()
async def get_condition_field(condition_guid: str):
    """
    Read one Condition field record (upstream get_condition).

    Parameters:
      - condition_guid (required): Condition record GUID.

    Read-only.
    """
    return await _call_upstream(
        tool_name="condition_get",
        payload={"guid": str(condition_guid)},
    )


@mcp.tool()
async def delete_condition_field(condition_guid: str):
    """
    Delete one Condition field record (upstream delete_condition).

    Parameters:
      - condition_guid (required): Condition record GUID.
    """
    return await _call_upstream(
        tool_name="condition_delete",
        payload={"guid": str(condition_guid)},
    )


# =========================================================
# ------------- ComponentCondition JsonLogic --------------
# =========================================================


@mcp.tool()
async def get_element_condition_json(
    component_id: str,
    element_guid: str,
    event_type: ElementConditionEventType,
):
    """
    Read ComponentCondition.conditionJson for one element + eventType.

    Uses upstream get_component_condition_list (no dedicated get-json tool in MCP).

    Parameters:
      - component_id (required): owner component GUID.
      - element_guid (required): element GUID.
      - event_type (required): Visibility | Enability | Required | … (MCP enum).

    Read-only.
    """
    payload = to_mcp_set_component_condition_payload(
        {
            "ownerComponentId": str(component_id),
            "componentElementId": str(element_guid),
            "eventType": event_type,
            "page": 1,
            "pageSize": 10,
        }
    )
    result = await _call_upstream(tool_name="componentCondition_list", payload=payload)
    if not result.get("success"):
        return result

    items = unwrap_upstream_list_items(unwrap_upstream_data(result))
    match = next(
        (
            row
            for row in items
            if str(row.get("componentElementId") or row.get("componentElementID") or "")
            == str(element_guid)
        ),
        items[0] if items else None,
    )
    condition_json = match.get("conditionJson") if isinstance(match, dict) else None
    parsed = None
    if condition_json:
        try:
            parsed = json.loads(condition_json)
        except json.JSONDecodeError:
            parsed = None
    return {
        **result,
        "componentId": component_id,
        "elementGuid": element_guid,
        "eventType": event_type,
        "componentConditionGuid": match.get("guid") if isinstance(match, dict) else None,
        "conditionJson": condition_json,
        "parsed": parsed,
    }


@mcp.tool()
async def set_element_condition_json(
    component_id: str,
    element_guid: str,
    event_type: ElementConditionEventType,
    condition_json: str | dict,
):
    """
    Save JsonLogic conditionJson on ComponentCondition (set_component_condition).

    Call **after** create_condition_field_from_* for each operand referenced in `var`.
    For visibility/enability, call element-server set_element_*_advanced_mode **after** this.

    Parameters:
      - component_id (required): owner component GUID.
      - element_guid (required): scoped element GUID.
      - event_type (required): Visibility | Enability | Required | … (MCP enum).
      - condition_json (required): JsonLogic object or JSON string (see get_condition_contract).
    """
    try:
        normalized = normalize_condition_json(condition_json)
        return await _call_upstream(
            tool_name="componentConditionJson_update",
            payload=to_mcp_set_component_condition_payload(
                {
                    "ownerComponentID": str(component_id),
                    "componentElementID": str(element_guid),
                    "eventType": event_type,
                    "conditionJson": normalized,
                }
            ),
        )
    except Exception as e:
        return {"success": False, "error": str(e)}


@mcp.tool()
async def clear_element_condition_json(
    component_id: str,
    element_guid: str,
    event_type: ElementConditionEventType,
):
    """
    Clear ComponentCondition.conditionJson (set_component_condition with null).

    Does not reset visibilityValue / enabilityValue on the element.
    """
    return await _call_upstream(
        tool_name="componentConditionJson_update",
        payload=to_mcp_set_component_condition_payload(
            {
                "ownerComponentID": str(component_id),
                "componentElementID": str(element_guid),
                "eventType": event_type,
                "conditionJson": None,
            }
        ),
    )
