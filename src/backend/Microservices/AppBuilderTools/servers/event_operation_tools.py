"""Event operations (ComponentEventRunQuery) — actions inside a component event."""
from __future__ import annotations

import json
import re
from typing import Any, Literal

from core.upstream import call_upstream as _call_upstream
from core.upstream import unwrap_upstream_record
from data.advanced_condition import normalize_condition_json

# Upstream typeRelatedEvent: NONE | ON_SUCCESS | ON_ERROR.
# Legacy aliases Root/None are accepted and normalized to NONE.
BranchType = Literal["NONE", "ON_SUCCESS", "ON_ERROR"]

# Required on every create/list: ROOT = event-level; otherwise parent operation GUID.
PARENT_ROOT = "ROOT"

OP_ALERT = "ALERT"
OP_CONFIRM = "CONFIRM"
OP_NAVIGATE = "NAVIGATE"
OP_DOWNLOAD_FILE = "DOWNLOAD_FILE"
OP_SET_VALUE = "SET_VALUE"
OP_API = "REMOTE_API"
OP_RUN_QUERY = "RUN_QUERY"
OP_CALL_PROPERTY = "CALL_FUNCTION_PROPERTY"
OP_FORM_SUBMIT = "FORM_SUBMIT"
OP_SET_CONTROL = "SET_CONTROL_VALUE"
OP_CLEAR_CONTROL = "CLEAR_CONTROL_VALUE"
OP_VALIDATE = "VALIDATION_ELEMENTS"
OP_CONDITION = "CONDITION"
OP_PRINT = "PRINT_ELEMENT"
OP_APP_STORE = "APP_STORE_METHOD_CALL"


def _to_screaming(value: str) -> str:
    text = value.strip()
    if not text:
        return text
    if "_" in text or text.isupper():
        return text.upper()
    return re.sub(r"(?<!^)(?=[A-Z])", "_", text).upper()


def _normalize_event_type(value: str | None) -> str | None:
    """Normalize any casing to upstream SCREAMING eventType."""
    if not value:
        return None
    return _to_screaming(str(value))


def _normalize_branch(value: str) -> str:
    """Normalize branch to upstream typeRelatedEvent (NONE|ON_SUCCESS|ON_ERROR)."""
    text = (value or "NONE").strip()
    upper = text.upper().replace("-", "_")
    if upper in ("", "ROOT", "NONE"):
        return "NONE"
    if upper in ("ON_SUCCESS", "ONSUCCESS"):
        return "ON_SUCCESS"
    if upper in ("ON_ERROR", "ONERROR"):
        return "ON_ERROR"
    return _to_screaming(text)


async def _fetch_event_record(event_guid: str) -> dict:
    result = await _call_upstream("componentEvent_get", {"guid": event_guid})
    if not result.get("success"):
        raise RuntimeError(result.get("error") or "get_component_event failed")
    return unwrap_upstream_record(result)


async def _resolve_event_context(event_guid: str) -> dict:
    record = await _fetch_event_record(event_guid)
    component_id = record.get("componentId")
    event_type = _normalize_event_type(record.get("eventType"))
    element_id = record.get("componentElementId")
    if not component_id:
        raise RuntimeError("componentId could not be resolved from event")
    if not event_type:
        raise RuntimeError("eventType could not be resolved from event")
    return {
        "componentId": str(component_id),
        "eventType": event_type,
        "componentElementId": str(element_id) if element_id else None,
    }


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
            "componentApiId is not an API component binding. "
            "Attach the API first with add_api_to_component."
        )
    return str(component_api_id), str(remote_api_id)


async def _resolve_javascript_function(javascript_function_id: str) -> str:
    """Validate guid is a component Javascript run-query; return runQueryId."""
    result = await _call_upstream(
        tool_name="runQuery_get",
        payload={"guid": str(javascript_function_id)},
    )
    if not result.get("success"):
        raise RuntimeError(result.get("error") or "get_run_query failed")
    record = unwrap_upstream_record(result)
    rtype = str(record.get("runQueryType") or "").replace("_", "").upper()
    if rtype not in ("JAVASCRIPT",):
        raise RuntimeError(
            f"javascript_function_id must be a Javascript function "
            f"(got runQueryType={record.get('runQueryType')!r}). "
            "Use list_javascript_functions / create_javascript_function."
        )
    return str(javascript_function_id)


def _prepare_operation_condition_json(
    condition_json: str | dict[str, Any] | None,
) -> str | None:
    """Validate/serialize JsonLogic for operation conditional execution."""
    if condition_json is None:
        return None
    text = str(condition_json).strip()
    if not text:
        return None
    return normalize_condition_json(condition_json)


def _build_create_payload(
    *,
    event_guid: str,
    operation_type: str,
    context: dict,
    name: str | None,
    branch: str,
    parent_operation_guid: str | None,
    service_id: str | None = None,
    remote_api_id: str | None = None,
    service_english_name: str | None = None,
    service_name: str | None = None,
    state_id: str | None = None,
    property_id: str | None = None,
    form_element_id: str | None = None,
    form_control_element_id: str | None = None,
    form_element_data: str | None = None,
    related_element_id: str | None = None,
    app_store_id: str | None = None,
    app_store_method_id: str | None = None,
    condition_json: str | None = None,
) -> dict:
    branch = _normalize_branch(branch)
    prepared_condition_json = _prepare_operation_condition_json(condition_json)
    payload: dict = {
        "componentEventId": event_guid,
        "componentId": context["componentId"],
        "eventType": _to_screaming(str(context["eventType"])),
        "operationType": _to_screaming(str(operation_type)),
        "typeRelatedEvent": branch,
        "runOrder": 1,
        "haveCondition": operation_type == OP_CONDITION or prepared_condition_json is not None,
        "keepValueInput": "DONT_KEEP_VALUE",
    }
    if name:
        payload["name"] = name
    if parent_operation_guid:
        payload["parentComponentEventRunQueryId"] = parent_operation_guid
    if context.get("componentElementId"):
        payload["componentElementId"] = context["componentElementId"]
    if prepared_condition_json is not None:
        payload["conditionJson"] = prepared_condition_json

    if operation_type == OP_API:
        payload["runQueryId"] = service_id
        payload["remoteApiId"] = remote_api_id
        if service_name:
            payload["runQueryName"] = service_name
        if service_english_name:
            payload["runQueryEnglishName"] = service_english_name
    elif operation_type == OP_RUN_QUERY:
        payload["runQueryId"] = service_id
    elif operation_type == OP_SET_VALUE:
        payload["componentStateId"] = state_id
    elif operation_type == OP_CALL_PROPERTY:
        payload["componentPropertyId"] = property_id
    elif operation_type in (
        OP_FORM_SUBMIT,
        OP_VALIDATE,
        OP_SET_CONTROL,
        OP_CLEAR_CONTROL,
    ):
        payload["formElementId"] = form_element_id
        if operation_type in (OP_SET_CONTROL, OP_CLEAR_CONTROL):
            payload["formControlElementId"] = form_control_element_id
        if form_element_data is not None:
            payload["formElementData"] = form_element_data
    elif operation_type == OP_PRINT:
        payload["relatedElementId"] = related_element_id
    elif operation_type == OP_APP_STORE:
        payload["appStoreId"] = app_store_id
        payload["appStoreMethodId"] = app_store_method_id

    return payload


async def _update_operation_input(input_guid: str, payload: dict) -> dict:
    """Update one operation input by its GUID (upstream resolves parent context)."""
    if not input_guid:
        return {"success": False, "error": "input_guid is required"}
    return await _call_upstream(
        "componentEventRunQueryValue_update",
        {"guid": str(input_guid), **payload},
    )


def _normalize_parent_operation_guid(value: str) -> str | None:
    """Return parent GUID, or None when value is Root (event-level)."""
    text = (value or "").strip()
    if not text or text.upper() == "ROOT":
        return None
    return text


def _validate_parent_for_branch(
    branch: str,
    parent_guid: str | None,
) -> dict | None:
    """OnSuccess/OnError must nest under a real parent GUID, not Root."""
    normalized = _normalize_branch(branch)
    if normalized not in ("ON_SUCCESS", "ON_ERROR"):
        return None
    if parent_guid:
        return None
    return {
        "success": False,
        "error": (
            f"branch={normalized} requires parent_operation_guid set to the parent "
            f"operation GUID, not {PARENT_ROOT!r}. Use the GUID from the parent create "
            "response or list_event_operations(event_guid, parent_operation_guid="
            f"{PARENT_ROOT!r})."
        ),
    }


async def _create_operation(
    event_guid: str,
    operation_type: str,
    *,
    parent_operation_guid: str,
    branch: BranchType,
    name: str | None = None,
    **bindings,
) -> dict:
    if not parent_operation_guid or not str(parent_operation_guid).strip():
        return {
            "success": False,
            "error": (
                f"parent_operation_guid is required: pass {PARENT_ROOT!r} for "
                "event-level operations, or the parent operation GUID when nesting."
            ),
        }
    resolved_parent = _normalize_parent_operation_guid(parent_operation_guid)
    parent_error = _validate_parent_for_branch(branch, resolved_parent)
    if parent_error:
        return parent_error
    try:
        context = await _resolve_event_context(event_guid)
        payload = _build_create_payload(
            event_guid=event_guid,
            operation_type=operation_type,
            context=context,
            name=name,
            branch=branch,
            parent_operation_guid=resolved_parent,
            **bindings,
        )
        return await _call_upstream("componentEventRunQuery_create", payload)
    except Exception as e:
        return {"success": False, "error": str(e)}


def register_event_operation_tools(mcp) -> None:
    """Attach event-operation MCP tools to the shared event-server instance."""

    @mcp.tool()
    async def list_event_operations(
        event_guid: str,
        parent_operation_guid: str,
        branch: BranchType,
    ):
        """
        List operations (عملیات) on one event.

        Parameters:
          - event_guid (required)
          - parent_operation_guid (required): `Root` for event-level ops, or parent
            operation GUID when listing `OnSuccess` / `OnError` children
          - branch (required): `Root` (main list), `OnSuccess`, or `OnError`
            — never null; use `Root` not `None`
        """
        try:
            context = await _resolve_event_context(event_guid)
            payload: dict = {
                "componentId": context["componentId"],
                "componentEventId": event_guid,
                "typeRelatedEvent": [_normalize_branch(branch)],
            }
            parent = _normalize_parent_operation_guid(parent_operation_guid)
            if parent:
                payload["parentComponentEventRunQueryId"] = parent
            return await _call_upstream("componentEventRunQuery_list", payload)
        except Exception as e:
            return {"success": False, "error": str(e)}

    @mcp.tool()
    async def get_event_operation(operation_guid: str):
        """Get one operation by GUID."""
        return await _call_upstream(
            "componentEventRunQuery_get", {"guid": operation_guid}
        )

    @mcp.tool()
    async def create_event_operation_alert(
        event_guid: str,
        parent_operation_guid: str,
        branch: BranchType,
        name: str | None = None,
        condition_json: str | None = None,
    ):
        """
        Add **show alert** (نمایش پیغام) to an event.

        `parent_operation_guid` (required): `Root` or parent operation GUID.
        `branch` (required): `Root` | `OnSuccess` | `OnError` — never null.
        `condition_json` (optional): JsonLogic — run this operation only when true
        (`haveCondition`). Same format as `/skills/advanced-condition/SKILL.md`.

        After create: `list_event_operation_inputs` → `set_event_operation_input_static`
        for alert text and model parameters.
        """
        return await _create_operation(
            event_guid,
            OP_ALERT,
            parent_operation_guid=parent_operation_guid,
            name=name or "نمایش پیغام",
            branch=branch,
            condition_json=condition_json,
        )

    @mcp.tool()
    async def create_event_operation_confirm(
        event_guid: str,
        parent_operation_guid: str,
        branch: BranchType,
        name: str | None = None,
        condition_json: str | None = None,
    ):
        """
        Add **confirm dialog** (تاییدیه) to an event.

        `parent_operation_guid` (required): `Root` or parent operation GUID.
        `branch` (required): `Root` | `OnSuccess` | `OnError` — never null.

        After create: set confirm inputs, then optional `OnSuccess` / `OnError` children.
        """
        return await _create_operation(
            event_guid,
            OP_CONFIRM,
            parent_operation_guid=parent_operation_guid,
            name=name or "تاییدیه",
            branch=branch,
            condition_json=condition_json,
        )

    @mcp.tool()
    async def create_event_operation_navigate(
        event_guid: str,
        parent_operation_guid: str,
        branch: BranchType,
        name: str | None = None,
        condition_json: str | None = None,
    ):
        """
        Add **navigate** (رفتن به آدرس) to an event.

        `parent_operation_guid` (required): `Root` or parent operation GUID.
        `branch` (required): `Root` | `OnSuccess` | `OnError` — never null.
        """
        return await _create_operation(
            event_guid,
            OP_NAVIGATE,
            parent_operation_guid=parent_operation_guid,
            name=name or "رفتن به آدرس",
            branch=branch,
            condition_json=condition_json,
        )

    @mcp.tool()
    async def create_event_operation_download(
        event_guid: str,
        parent_operation_guid: str,
        branch: BranchType,
        name: str | None = None,
        condition_json: str | None = None,
    ):
        """
        Add **download file** operation to an event.

        `parent_operation_guid` (required): `Root` or parent operation GUID.
        `branch` (required): `Root` | `OnSuccess` | `OnError` — never null.
        """
        return await _create_operation(
            event_guid,
            OP_DOWNLOAD_FILE,
            parent_operation_guid=parent_operation_guid,
            name=name or "دانلود فایل",
            branch=branch,
            condition_json=condition_json,
        )

    @mcp.tool()
    async def create_event_operation_set_state(
        event_guid: str,
        state_id: str,
        parent_operation_guid: str,
        branch: BranchType,
        name: str | None = None,
        condition_json: str | None = None,
    ):
        """
        Add **change state** (تغییر متغیر) to an event.

        Parameters:
          - state_id (required): state GUID from `list_component_states`
          - parent_operation_guid (required): `Root` or parent operation GUID
          - branch (required): `Root` | `OnSuccess` | `OnError` — never null
        """
        return await _create_operation(
            event_guid,
            OP_SET_VALUE,
            parent_operation_guid=parent_operation_guid,
            name=name,
            branch=branch,
            state_id=state_id,
            condition_json=condition_json,
        )

    @mcp.tool()
    async def create_event_operation_call_api(
        event_guid: str,
        componentApiId: str,
        parent_operation_guid: str,
        branch: BranchType,
        name: str | None = None,
        condition_json: str | None = None,
    ):
        """
        Add **API call** (فراخوانی API) to an event.

        Provide `componentApiId` from `list_component_api_services` / `add_api_to_component`.
        `parent_operation_guid` (required): `Root` or parent operation GUID.
        `branch` (required): `Root` | `OnSuccess` | `OnError` — never null.

        After create: `sync_event_operation` → `list_event_operation_inputs` → set inputs.
        """
        if not componentApiId:
            return {
                "success": False,
                "error": "componentApiId is required.",
            }
        try:
            _, resolved_remote_api_id = await _resolve_component_api_binding(
                componentApiId
            )
        except Exception as e:
            return {"success": False, "error": str(e)}
        return await _create_operation(
            event_guid,
            OP_API,
            parent_operation_guid=parent_operation_guid,
            name=name,
            branch=branch,
            service_id=componentApiId,
            remote_api_id=resolved_remote_api_id,
            condition_json=condition_json,
        )

    @mcp.tool()
    async def create_event_operation_call_javascript(
        event_guid: str,
        javascript_function_id: str,
        parent_operation_guid: str,
        branch: BranchType,
        name: str | None = None,
        condition_json: str | None = None,
    ):
        """
        Add **call Javascript function** to an event.

        Invokes a Javascript function defined on this component
        (``create_javascript_function`` / ``list_javascript_functions``).
        Upstream: ``operationType=RunQuery`` with ``runQueryId`` only
        (no ``remoteApiId`` — that is for ``create_event_operation_call_api``).

        Resolve ``javascript_function_id`` with ``list_javascript_functions``.

        After create: ``sync_event_operation`` → ``list_event_operation_inputs`` →
        set each input. Supports OnSuccess / OnError children.

        ``parent_operation_guid`` (required): ``Root`` or parent operation GUID.
        ``branch`` (required): ``Root`` | ``OnSuccess`` | ``OnError`` — never null.
        """
        if not javascript_function_id:
            return {
                "success": False,
                "error": "javascript_function_id is required.",
            }
        try:
            run_query_id = await _resolve_javascript_function(javascript_function_id)
        except Exception as e:
            return {"success": False, "error": str(e)}
        return await _create_operation(
            event_guid,
            OP_RUN_QUERY,
            parent_operation_guid=parent_operation_guid,
            name=name,
            branch=branch,
            service_id=run_query_id,
            condition_json=condition_json,
        )

    @mcp.tool()
    async def create_event_operation_call_property(
        event_guid: str,
        property_id: str,
        parent_operation_guid: str,
        branch: BranchType,
        name: str | None = None,
        condition_json: str | None = None,
    ):
        """
        Add **call component function property** (designer: call component parameter) to an event.

        Use when a component **property** has ``parameterType="FUNCTION"`` and you
        want an event to **invoke** that function property (upstream
        ``CallFunctionProperty`` / designer ``CALL_FUNCTION_PROPERTY``).

        Resolve ``property_id`` with:
          ``list_component_properties(componentId, parameterType="FUNCTION")``
        Create the Function property first if needed
        (``create_component_property(..., parameterType="FUNCTION", schemaJson=...)``
        — ``schemaJson`` defines the function **inputs**).

        After create: ``sync_event_operation`` → ``list_event_operation_inputs`` →
        set each input (same pattern as API call). Supports OnSuccess / OnError children.

        ``parent_operation_guid`` (required): ``Root`` or parent operation GUID.
        ``branch`` (required): ``Root`` | ``OnSuccess`` | ``OnError`` — never null.
        """
        if not property_id:
            return {"success": False, "error": "property_id is required."}

        prop_result = await _call_upstream(
            tool_name="componentProperty_get",
            payload={"guid": str(property_id)},
        )
        if prop_result.get("success"):
            record = unwrap_upstream_record(prop_result)
            ptype = str(record.get("parameterType") or "").upper()
            if ptype and ptype not in ("FUNCTION",):
                return {
                    "success": False,
                    "error": (
                        f"property_id must be a Function property "
                        f"(got parameterType={record.get('parameterType')!r}). "
                        "Use list_component_properties(..., parameterType='FUNCTION')."
                    ),
                }

        return await _create_operation(
            event_guid,
            OP_CALL_PROPERTY,
            parent_operation_guid=parent_operation_guid,
            name=name,
            branch=branch,
            property_id=property_id,
            condition_json=condition_json,
        )

    @mcp.tool()
    async def create_event_operation_submit_form(
        event_guid: str,
        form_element_id: str,
        parent_operation_guid: str,
        branch: BranchType,
        name: str | None = None,
        condition_json: str | None = None,
    ):
        """
        Add **form submit** to an event.

        `parent_operation_guid` (required): `Root` or parent operation GUID.
        `branch` (required): `Root` | `OnSuccess` | `OnError` — never null.
        """
        return await _create_operation(
            event_guid,
            OP_FORM_SUBMIT,
            parent_operation_guid=parent_operation_guid,
            name=name,
            branch=branch,
            form_element_id=form_element_id,
            condition_json=condition_json,
        )

    @mcp.tool()
    async def create_event_operation_set_form_field(
        event_guid: str,
        form_element_id: str,
        field_element_id: str,
        parent_operation_guid: str,
        branch: BranchType,
        name: str | None = None,
        condition_json: str | None = None,
    ):
        """
        Add **set form field value** to an event.

        `parent_operation_guid` (required): `Root` or parent operation GUID.
        `branch` (required): `Root` | `OnSuccess` | `OnError` — never null.
        """
        return await _create_operation(
            event_guid,
            OP_SET_CONTROL,
            parent_operation_guid=parent_operation_guid,
            name=name,
            branch=branch,
            form_element_id=form_element_id,
            form_control_element_id=field_element_id,
            condition_json=condition_json,
        )

    @mcp.tool()
    async def create_event_operation_clear_form_field(
        event_guid: str,
        form_element_id: str,
        field_element_id: str,
        parent_operation_guid: str,
        branch: BranchType,
        name: str | None = None,
        condition_json: str | None = None,
    ):
        """
        Add **clear form field value** to an event.

        `parent_operation_guid` (required): `Root` or parent operation GUID.
        `branch` (required): `Root` | `OnSuccess` | `OnError` — never null.
        """
        return await _create_operation(
            event_guid,
            OP_CLEAR_CONTROL,
            parent_operation_guid=parent_operation_guid,
            name=name,
            branch=branch,
            form_element_id=form_element_id,
            form_control_element_id=field_element_id,
            condition_json=condition_json,
        )

    @mcp.tool()
    async def create_event_operation_validate_form(
        event_guid: str,
        form_element_id: str,
        field_element_ids: list[str],
        parent_operation_guid: str,
        branch: BranchType,
        name: str | None = None,
        condition_json: str | None = None,
    ):
        """
        Add **validate form fields** to an event.

        `parent_operation_guid` (required): `Root` or parent operation GUID.
        `branch` (required): `Root` | `OnSuccess` | `OnError` — never null.
        """
        return await _create_operation(
            event_guid,
            OP_VALIDATE,
            parent_operation_guid=parent_operation_guid,
            name=name,
            branch=branch,
            form_element_id=form_element_id,
            form_element_data=json.dumps(
                [{"guid": g} for g in field_element_ids]
            ),
            condition_json=condition_json,
        )

    @mcp.tool()
    async def create_event_operation_condition(
        event_guid: str,
        condition_json: str,
        parent_operation_guid: str,
        branch: BranchType,
        name: str | None = None,
    ):
        """
        Add an **if/else condition** operation to an event (upstream ``Condition``).

        ``condition_json`` (required): AdvancedCondition JsonLogic — same format as
        element visibility / enability. Build operands with
        ``create_condition_field_from_*`` + ``build_condition_var``; top level must
        be ``and`` or ``or``. See ``/skills/advanced-condition/SKILL.md``.

        After create, nest child operations under this node's GUID:
          - ``branch="ON_SUCCESS"`` — if branch (condition true)
          - ``branch="ON_ERROR"`` — else branch (condition false)

        Example:
          cond = create_event_operation_condition(event_guid, condition_json, "Root", "Root")
          create_event_operation_alert(event_guid, parent=cond.guid, branch="ON_SUCCESS", ...)
          create_event_operation_alert(event_guid, parent=cond.guid, branch="ON_ERROR", ...)

        Not the same as optional ``condition_json`` on other operations (that only
        gates a single operation without if/else children).

        ``parent_operation_guid`` (required): ``Root`` or parent operation GUID.
        ``branch`` (required): ``Root`` | ``OnSuccess`` | ``OnError`` — never null.
        """
        return await _create_operation(
            event_guid,
            OP_CONDITION,
            parent_operation_guid=parent_operation_guid,
            name=name or "شرط",
            branch=branch,
            condition_json=condition_json,
        )

    @mcp.tool()
    async def create_event_operation_print(
        event_guid: str,
        element_id: str,
        parent_operation_guid: str,
        branch: BranchType,
        name: str | None = None,
        condition_json: str | None = None,
    ):
        """
        Add **print element** operation.

        `parent_operation_guid` (required): `Root` or parent operation GUID.
        `branch` (required): `Root` | `OnSuccess` | `OnError` — never null.
        """
        return await _create_operation(
            event_guid,
            OP_PRINT,
            parent_operation_guid=parent_operation_guid,
            name=name,
            branch=branch,
            related_element_id=element_id,
            condition_json=condition_json,
        )

    @mcp.tool()
    async def create_event_operation_app_store(
        event_guid: str,
        app_store_id: str,
        method_id: str,
        parent_operation_guid: str,
        branch: BranchType,
        name: str | None = None,
        condition_json: str | None = None,
    ):
        """
        Add **App Store method call** to an event.

        `parent_operation_guid` (required): `Root` or parent operation GUID.
        `branch` (required): `Root` | `OnSuccess` | `OnError` — never null.
        """
        return await _create_operation(
            event_guid,
            OP_APP_STORE,
            parent_operation_guid=parent_operation_guid,
            name=name,
            branch=branch,
            app_store_id=app_store_id,
            app_store_method_id=method_id,
            condition_json=condition_json,
        )

    @mcp.tool()
    async def update_event_operation(
        operation_guid: str,
        component_id: str,
        name: str | None = None,
        condition_json: str | None = None,
        have_condition: bool | None = None,
    ):
        """
        Update operation display name and/or conditional execution (اجرای مشروط).

        Parameters:
          - condition_json: JsonLogic string (same format as advanced-condition skill).
            Sets `haveCondition=true` when provided.
          - have_condition: pass `false` to remove conditional execution from a non-Condition
            operation (clears stored conditionJson).

        Operation bindings (API, state, form, …) are fixed at create time.
        """
        payload: dict = {"guid": operation_guid, "componentId": component_id}
        if name is not None:
            payload["name"] = name
        if have_condition is False:
            payload["haveCondition"] = False
            payload["conditionJson"] = None
        elif condition_json is not None:
            prepared = _prepare_operation_condition_json(condition_json)
            if prepared is None:
                return {"success": False, "error": "condition_json must not be empty"}
            payload["conditionJson"] = prepared
            payload["haveCondition"] = True
        return await _call_upstream("componentEventRunQuery_updateSimple", payload)

    @mcp.tool()
    async def delete_event_operation(operation_guid: str):
        """Delete one operation. Destructive."""
        return await _call_upstream(
            "componentEventRunQuery_delete", {"guid": operation_guid}
        )

    @mcp.tool()
    async def sync_event_operation(operation_guid: str):
        """
        Refresh input-parameter list after creating an operation that has inputs.

        Call after ``create_event_operation_call_api``,
        ``create_event_operation_call_javascript``, or
        ``create_event_operation_call_property``.
        """
        return await _call_upstream(
            "componentEventRunQuery_sync",
            {"componentEventRunQueryId": operation_guid},
        )

    @mcp.tool()
    async def list_event_operation_inputs(operation_guid: str):
        """List input parameters for one operation."""
        return await _call_upstream(
            "componentEventRunQueryValue_list",
            {
                "compEventRunQueryID": operation_guid,
                "parentId": None,
                "page": 1,
                "pageSize": 999,
            },
        )

    @mcp.tool()
    async def set_event_operation_input_static(
        input_guid: str,
        value: str,
    ):
        """Set a static text/value on an operation input (by input GUID)."""
        return await _update_operation_input(
            input_guid,
            {
                "parameterType": "STATIC_VALUE",
                "parameterValue": value,
            },
        )

    @mcp.tool()
    async def set_event_operation_input_program_assistant(
        input_guid: str,
        code: str,
    ):
        """
        Bind an operation input via **Program Assistant** (by input GUID).

        Upstream: ``parameterType=Formula``, ``parameterValue`` = ``code``.

        Unlike ``set_event_operation_input_static``, the value is embedded **as code**,
        not as a string literal:
          - static ``true`` → becomes the string ``'true'`` in generated code
          - program assistant ``true`` → becomes the boolean ``true`` in generated code

        **Prefer dedicated wizard tools** when they fit:
          ``_static``, ``_from_state``, ``_from_property``, ``_from_api``, ``_from_form``.
        Those stay on the designer assign-value path. Program Assistant can encode the
        same ideas in free-form code, but that **leaves the wizard** — use it only for
        special cases (custom expressions the wizard cannot express).
        """
        if code is None:
            return {"success": False, "error": "code is required"}
        return await _update_operation_input(
            input_guid,
            {
                "parameterType": "FORMULA",
                "parameterValue": code,
            },
        )

    @mcp.tool()
    async def set_event_operation_input_from_state(
        input_guid: str,
        state_id: str,
        propertyKey: str | None = None,
    ):
        """
        Bind an operation input from a component state (by input GUID).

        Optional `propertyKey` → `parameterValue` — nested field key inside the state
        object (e.g. "name", "lastname"), not a GUID.
        """
        payload: dict = {
            "parameterType": "STATE",
            "inputComponentStateId": state_id,
        }
        if propertyKey:
            payload["parameterValue"] = propertyKey
        return await _update_operation_input(input_guid, payload)

    @mcp.tool()
    async def set_event_operation_input_from_property(
        input_guid: str,
        property_id: str,
        propertyKey: str | None = None,
    ):
        """
        Bind an operation input from a component property (by input GUID).

        Optional `propertyKey` → `parameterValue` — nested field key on an object/array
        property (e.g. "name", "lastname"), not a GUID.
        """
        payload: dict = {
            "parameterType": "PROP",
            "inputComponentPropertyId": property_id,
        }
        if propertyKey:
            payload["parameterValue"] = propertyKey
        return await _update_operation_input(input_guid, payload)

    @mcp.tool()
    async def set_event_operation_input_from_api(
        input_guid: str,
        componentApiId: str,
        api_output_parameter_id: str,
    ):
        """
        Bind an operation input from another API's output (by input GUID).

        Use `componentApiId` from `list_component_api_services` / `add_api_to_component`
        — **not** app-level `apiId`.

        `api_output_parameter_id` → `callRunQueryRemoteApiParameterId` (API OUTPUT param).
        Discover params: `get_component_api_service(componentApiId)` → `remoteApiId`
        → `get_api_parameter_list(remoteApiId, parameterKind="Output")`.
        """
        if not api_output_parameter_id:
            return {
                "success": False,
                "error": "api_output_parameter_id is required",
            }
        try:
            _, remote_api_id = await _resolve_component_api_binding(componentApiId)
        except Exception as e:
            return {"success": False, "error": str(e)}

        return await _update_operation_input(
            input_guid,
            {
                "parameterType": "REMOTE_API_CALL",
                "callRunQueryId": componentApiId,
                "remoteApiId": remote_api_id,
                "callRunQueryRemoteApiParameterId": api_output_parameter_id,
            },
        )

    @mcp.tool()
    async def set_event_operation_input_from_form(
        input_guid: str,
        formLoaderId: str,
        formElementId: str,
        parameterValue: str | None = None,
    ):
        """
        Bind an operation input from a form field (by input GUID).

        Matches designer AssignValueToRunQueryValue → FORM:
          - `formLoaderId` → `inputFormId` (FormLoader element guid)
          - `formElementId` → `inputFormElementId` (field element guid inside that form)

        Optional `parameterValue` — JSON array of row/index selectors when the field
        sits under a grid/card (designer `FORM_PROP_INDEX`); omit for a normal field.
        """
        if not formLoaderId or not formElementId:
            return {
                "success": False,
                "error": "formLoaderId and formElementId are required",
            }
        payload: dict = {
            "parameterType": "FORM",
            "inputFormId": formLoaderId,
            "inputFormElementId": formElementId,
        }
        if parameterValue is not None:
            payload["parameterValue"] = parameterValue
        return await _update_operation_input(input_guid, payload)

    @mcp.tool()
    async def set_event_operation_input_from_app_store(
        input_guid: str,
        app_store_id: str,
        app_store_property_id: str,
        propertyKey: str | None = None,
    ):
        """
        Bind an operation input from a Public Data (App Store) property.

        Upstream: parameterType=AppStore,
          inputAppStoreId / inputAppStorePropertyId.
        Optional `propertyKey` → `parameterValue` (nested expression).

        Resolve GUIDs via ``list_app_stores`` / ``list_app_store_properties``
        on app-store-server.
        """
        if not input_guid or not app_store_id or not app_store_property_id:
            return {
                "success": False,
                "error": "input_guid, app_store_id and app_store_property_id are required",
            }
        payload: dict = {
            "parameterType": "APP_STORE",
            "inputAppStoreId": app_store_id,
            "inputAppStorePropertyId": app_store_property_id,
        }
        if propertyKey:
            payload["parameterValue"] = propertyKey
        return await _update_operation_input(input_guid, payload)
