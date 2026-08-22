"""DTO values, local variables, semantic conditions, and value binding."""
from __future__ import annotations

import json
from typing import Any

from core.payloads import list_query_payload, omit_none
from core.upstream import call_upstream
from features.application_service.contracts import ValueSource
from features.application_service.graph import (
    configure_application_service_element,
    get_application_service_graph,
)
from features.application_service.support import (
    created_guid,
    failure,
    upstream_item,
    upstream_items,
)

_VALUE_LIST = "applicationServiceElementValue_list"
_VALUE_GET = "applicationServiceElementValue_get"
_VALUE_CREATE = "applicationServiceElementValue_create"
_VALUE_UPDATE = "applicationServiceElementValue_update"
_VALUE_DELETE = "applicationServiceElementValue_delete"
_VALUE_SET = "applicationServiceElementValue_setValueCreate"
_VALUE_REORDER = "applicationServiceElementValue_reorder"
_VARIABLE_LIST = "variableAssignment_list"
_VARIABLE_GET = "variableAssignment_get"
_VARIABLE_CREATE = "variableAssignment_create"
_VARIABLE_UPDATE = "variableAssignment_update"
_VARIABLE_DELETE = "variableAssignment_delete"
_CONSTANT_CREATE = "variableAssignment_createConstant"

_BINARY_CONDITION_OPERATORS = {
    "equals": "==",
    "not_equals": "!=",
    "greater_than": ">",
    "greater_than_or_equal": ">=",
    "less_than": "<",
    "less_than_or_equal": "<=",
}

_SOURCE_OPERAND_TYPE: dict[ValueSource, str] = {
    "INPUT_DTO": "INPUT_DTO",
    "OUTPUT_DTO": "OUTPUT_DTO",
    "LOCAL_VARIABLE": "LOCAL_VARIABLE",
    "CONSTANT": "CONSTANT_VALUE",
    "CONSTANT_VALUE": "CONSTANT_VALUE",
    "FORMULA": "FORMULA",
    "ENTITY_PROPERTY": "ENTITY_PROPERTY",
    "ELEMENT_OUTPUT": "LOCAL_VARIABLE",
    "CONTEXT": "USER_CONTEXT",
    "USER_CONTEXT": "USER_CONTEXT",
    "ENUM_VALUE": "ENUM_VALUE",
    "SYSTEM_ENUM_VALUE": "SYSTEM_ENUM_VALUE",
    "DATA_TRANSFER_OBJECT": "DATA_TRANSFER_OBJECT",
    "ENTITY_OBJECT": "ENTITY_OBJECT",
    "WORKFLOW_PROPERTIES_CONTEXT": "WORKFLOW_PROPERTIES_CONTEXT",
    "GLOBAL_VARIABLE": "GLOBAL_VARIABLE",
    "ACTIVITIES": "ACTIVITIES",
    "DECISION_DATA": "DECISION_DATA",
    "LIST_LINQ": "LIST_LINQ",
    "WORKFLOW_ENTITY_PROPERTY": "WORKFLOW_ENTITY_PROPERTY",
    "NEXT_STEP": "NEXT_STEP",
    "ENTITY_PROPERTY_FROM_METHOD": "ENTITY_PROPERTY_FROM_METHOD",
    "FACT": "FACT",
    "PROJECT_KEY": "PROJECT_KEY",
    "GLOBAL_VARIABLE_CODE": "GLOBAL_VARIABLE_CODE",
    "WORKFLOW_ENUM_VALUE": "WORKFLOW_ENUM_VALUE",
    "LAST_PROCESS_RESULT": "LAST_PROCESS_RESULT",
    "PROCESS_RESULT": "PROCESS_RESULT",
    "ACTOR_GUID": "ACTOR_GUID",
    "COMMON_RESOURCE": "COMMON_RESOURCE",
    "ENTITY_METHOD": "ENTITY_METHOD",
}


def _query_builder_variable(reference: Any) -> dict[str, str]:
    if isinstance(reference, str):
        try:
            parsed = json.loads(reference)
        except (TypeError, ValueError):
            parsed = None
        if isinstance(parsed, dict) and parsed.get("guid"):
            return {"var": reference}
        reference = {"guid": reference, "label": reference}
    if not isinstance(reference, dict) or not (
        reference.get("guid") or reference.get("assignmentId")
    ):
        raise ValueError("Condition fields require a VariableAssignment guid.")
    assignment_id = reference.get("guid") or reference.get("assignmentId")
    field: dict[str, Any] = {
        "conditionValueType": reference.get(
            "conditionValueType",
            "STRING##SINGLE##NULL",
        ),
        "guid": assignment_id,
        "label": reference.get("label") or str(assignment_id),
    }
    if reference.get("canCheckIsNull") is not None:
        field["canCheckIsNull"] = reference["canCheckIsNull"]
    return {"var": json.dumps(field, ensure_ascii=False, separators=(",", ":"))}


def _query_builder_node(node: dict[str, Any]) -> dict[str, Any]:
    combinator = node.get("all") if "all" in node else node.get("any")
    if combinator is not None:
        if not isinstance(combinator, list) or not combinator:
            raise ValueError("Condition groups require a non-empty all/any list.")
        return {
            "and" if "all" in node else "or": [
                _query_builder_node(child)
                for child in combinator
            ]
        }
    field = node.get("field")
    operator = node.get("operator")
    if not field or not operator:
        raise ValueError("Condition leaves require field and a supported semantic operator.")
    left = _query_builder_variable(field)
    if operator in ("is_null", "is_not_null"):
        return {"==" if operator == "is_null" else "!=": [left, None]}
    if operator in ("is_empty", "is_not_empty"):
        return {"==" if operator == "is_empty" else "!=": [left, ""]}
    if operator in ("is_empty_guid", "is_not_empty_guid"):
        logic_operator = (
            "IS_EMPTY_GUID"
            if operator == "is_empty_guid"
            else "IS_NOT_EMPTY_GUID"
        )
        return {logic_operator: [left]}

    value = node.get("value")
    value_source = str(node.get("valueSource") or "CONSTANT").upper()
    right = (
        _query_builder_variable(value)
        if value_source in {"FIELD", "VARIABLE", "VARIABLE_ASSIGNMENT"}
        else value
    )
    if operator in _BINARY_CONDITION_OPERATORS:
        return {_BINARY_CONDITION_OPERATORS[operator]: [left, right]}
    if operator == "contains":
        return {"in": [right, left]}
    if operator == "in":
        return {"in": [left, right]}
    if operator == "not_in":
        return {"!": {"in": [left, right]}}
    raise ValueError(f"Unsupported semantic condition operator: {operator}")


async def list_application_service_element_values(
    applicationServiceElementId: str,
    page: int | None = None,
    pageSize: int | None = None,
):
    """List configurable input/output values of one CodeFlow element."""
    return await call_upstream(
        tool_name=_VALUE_LIST,
        payload=list_query_payload(
            applicationServiceElementId=applicationServiceElementId,
            page=page,
            pageSize=pageSize,
        ),
    )


async def get_application_service_element_value(guid: str):
    """Get one element value and its current assignment."""
    return await call_upstream(tool_name=_VALUE_GET, payload={"guid": guid})


async def create_application_service_element_value(
    applicationServiceElementId: str,
    configuration: dict[str, Any],
):
    """Create an element value using the upstream type-specific configuration."""
    return await call_upstream(
        tool_name=_VALUE_CREATE,
        payload={
            "isActive": True,
            **configuration,
            "applicationServiceElementId": applicationServiceElementId,
        },
    )


async def update_application_service_element_value(
    guid: str,
    configuration: dict[str, Any],
):
    """Update an element value without restricting catalog-owned fields."""
    if not configuration:
        return failure("configuration must contain at least one field.")
    return await call_upstream(
        tool_name=_VALUE_UPDATE,
        payload={**configuration, "guid": guid},
    )


async def delete_application_service_element_value(guid: str):
    """Delete one ApplicationService element value."""
    return await call_upstream(tool_name=_VALUE_DELETE, payload={"guid": guid})


async def reorder_application_service_element_values(
    applicationServiceElementId: str,
    guid: str,
    beforeItemGuid: str | None = None,
    afterItemGuid: str | None = None,
):
    """Move one element value between its optional before/after neighbors."""
    return await call_upstream(
        tool_name=_VALUE_REORDER,
        payload={
            "guid": guid,
            "applicationServiceElementId": applicationServiceElementId,
            "beforeItemGuid": beforeItemGuid,
            "afterItemGuid": afterItemGuid,
        },
    )


async def bind_application_service_element_value(
    elementValueId: str,
    applicationServiceId: str,
    source: ValueSource,
    sourceId: str | None = None,
    value: Any | None = None,
    formula: str | None = None,
    contextKey: str | None = None,
    resumeVariableAssignmentId: str | None = None,
    parentSourceId: str | None = None,
    path: str | list[dict[str, Any]] | None = None,
    customOutputType: str | None = None,
    builtInFunction: str | None = None,
    functionParameters: str | None = None,
    defaultValue: str | None = None,
    mappingGuid: str | None = None,
    operandParentDtoId: str | None = None,
    useExpression: bool | None = None,
    typeCastingTargetType: str | None = None,
    castingEnumId: str | None = None,
    castingNullability: str | None = None,
    groupId: str | None = None,
    conditionalJsonValue: str | None = None,
):
    """Bind a value from DTO, local, constant, formula, entity, prior output, context, or enum."""
    if source in {"CONSTANT", "CONSTANT_VALUE"} and value is None:
        return failure("value is required for a CONSTANT binding.")
    if source == "FORMULA" and not formula:
        return failure("formula is required for a FORMULA binding.")
    if source in {"CONTEXT", "USER_CONTEXT"} and not (contextKey or sourceId):
        return failure("contextKey is required for a CONTEXT binding.")
    identifier_sources = {
        "INPUT_DTO",
        "OUTPUT_DTO",
        "LOCAL_VARIABLE",
        "ENTITY_PROPERTY",
        "ELEMENT_OUTPUT",
        "ENUM_VALUE",
        "SYSTEM_ENUM_VALUE",
        "DATA_TRANSFER_OBJECT",
        "ENTITY_OBJECT",
        "WORKFLOW_PROPERTIES_CONTEXT",
        "GLOBAL_VARIABLE",
        "ACTIVITIES",
        "DECISION_DATA",
        "LIST_LINQ",
        "WORKFLOW_ENTITY_PROPERTY",
        "NEXT_STEP",
        "ENTITY_PROPERTY_FROM_METHOD",
        "FACT",
        "PROJECT_KEY",
        "GLOBAL_VARIABLE_CODE",
        "WORKFLOW_ENUM_VALUE",
        "LAST_PROCESS_RESULT",
        "PROCESS_RESULT",
        "ACTOR_GUID",
        "COMMON_RESOURCE",
        "ENTITY_METHOD",
    }
    if source in identifier_sources and not sourceId:
        return failure(f"sourceId is required for a {source} binding.")
    if source in {"CONSTANT", "CONSTANT_VALUE"}:
        operand = value if isinstance(value, str) else json.dumps(
            value,
            ensure_ascii=False,
            separators=(",", ":"),
        )
    elif source == "FORMULA":
        operand = formula
    elif source in {"CONTEXT", "USER_CONTEXT"}:
        operand = contextKey or sourceId
    else:
        operand = sourceId
    element_value_response = await call_upstream(
        tool_name=_VALUE_GET,
        payload={"guid": elementValueId},
    )
    element_value, element_value_error = upstream_item(
        element_value_response,
        "ApplicationService element value",
    )
    if element_value_error:
        return element_value_error
    assert element_value is not None
    parent_element_id = element_value.get("applicationServiceElementId")
    assignment_name = f"AI_BINDING:{elementValueId}"
    variable_id = resumeVariableAssignmentId

    if not variable_id and parent_element_id:
        values_response = await call_upstream(
            tool_name=_VALUE_LIST,
            payload=list_query_payload(
                applicationServiceElementId=parent_element_id,
                page=1,
                pageSize=200,
            ),
        )
        if not values_response.get("success"):
            return values_response
        current_value = next(
            (
                item
                for item in upstream_items(values_response)
                if str(item.get("guid")) == elementValueId
            ),
            None,
        )
        current_assignment_id = (
            current_value.get("valueVariableAssignmentId")
            if current_value
            else None
        )
        if current_assignment_id:
            current_assignment_response = await call_upstream(
                tool_name=_VARIABLE_GET,
                payload={"guid": current_assignment_id},
            )
            current_assignment, _ = upstream_item(
                current_assignment_response,
                "VariableAssignment",
            )
            if current_assignment and current_assignment.get("name") == assignment_name:
                variable_id = str(current_assignment_id)

    assignment_payload = omit_none(
        ownerApplicationServiceId=applicationServiceId,
        parentElementId=parent_element_id,
        operand=str(operand) if operand is not None else None,
        operandType=_SOURCE_OPERAND_TYPE[source],
        name=assignment_name,
        parentOperand=parentSourceId,
        jsonValue=(
            path
            if isinstance(path, str)
            else json.dumps(path, ensure_ascii=False, separators=(",", ":"))
            if path is not None
            else None
        ),
        customOutputType=customOutputType,
        builtInFunction=builtInFunction,
        functionParameters=functionParameters,
        defaultValue=defaultValue,
        mappingGuid=mappingGuid,
        operandParentDtoId=operandParentDtoId,
        useExpression=useExpression,
        typeCastingTargetType=typeCastingTargetType,
        castingEnumId=castingEnumId,
        castingNullability=castingNullability,
        groupId=groupId,
        conditionalJsonValue=conditionalJsonValue,
    )
    variable = await call_upstream(
        tool_name=_VARIABLE_UPDATE if variable_id else _VARIABLE_CREATE,
        payload={"guid": variable_id, **assignment_payload}
        if variable_id
        else assignment_payload,
    )
    if not variable.get("success"):
        return variable
    variable_id = variable_id or created_guid(variable)
    if not variable_id:
        return failure("Upstream did not return the created VariableAssignment guid.")
    assigned = await call_upstream(
        tool_name=_VALUE_UPDATE,
        payload={
            "guid": elementValueId,
            "valueVariableAssignmentId": variable_id,
        },
    )
    if not assigned.get("success"):
        return {
            **assigned,
            "data": {
                "variableAssignmentId": variable_id,
                "resumeRequired": True,
                "upstream": assigned.get("data"),
            },
        }
    graph = await get_application_service_graph(applicationServiceId)
    if not graph.get("success"):
        return graph
    return {
        "success": True,
        "data": {
            "variableAssignmentId": variable_id,
            "assignment": assigned.get("data"),
            "graph": graph.get("data"),
        },
    }


async def bind_application_service_element_value_to_enum(
    elementValueId: str,
    applicationServiceId: str,
    enumItemId: str,
):
    """Bind an element value to a custom Enum item."""
    return await bind_application_service_element_value(
        elementValueId,
        applicationServiceId,
        "ENUM_VALUE",
        sourceId=enumItemId,
    )


async def bind_application_service_element_value_to_system_enum(
    elementValueId: str,
    applicationServiceId: str,
    systemEnumItemId: str,
):
    """Bind an element value to a read-only SystemEnum item."""
    return await bind_application_service_element_value(
        elementValueId,
        applicationServiceId,
        "SYSTEM_ENUM_VALUE",
        sourceId=systemEnumItemId,
    )


async def list_variable_assignments(
    groupId: str,
):
    """List assignments in one explicit conditional-assignment group."""
    return await call_upstream(
        tool_name=_VARIABLE_LIST,
        payload=list_query_payload(
            groupId=groupId,
        ),
    )


async def get_variable_assignment(guid: str):
    """Get one local-variable assignment."""
    return await call_upstream(tool_name=_VARIABLE_GET, payload={"guid": guid})


async def create_variable_assignment(
    applicationServiceId: str,
    name: str,
    configuration: dict[str, Any] | None = None,
):
    """Create a local or derived variable."""
    return await call_upstream(
        tool_name=_VARIABLE_CREATE,
        payload={
            **(configuration or {}),
            "ownerApplicationServiceId": applicationServiceId,
            "name": name,
        },
    )


async def create_application_service_set_value(
    applicationServiceElementId: str,
    applicationServiceId: str,
    variableAssignmentId: str | None = None,
    setValueType: str = "PARTIAL",
):
    """Create a partial/total SetValue assignment through its focused upstream mutation."""
    return await call_upstream(
        tool_name=_VALUE_SET,
        payload=omit_none(
            applicationServiceElementId=applicationServiceElementId,
            applicationServiceId=applicationServiceId,
            variableAssignmentId=variableAssignmentId,
            setValueType=setValueType,
        ),
    )


async def create_constant_variable_assignment(
    applicationServiceId: str,
    name: str,
    value: Any,
    applicationServiceElementId: str | None = None,
    operandType: int | None = None,
):
    """Create a typed constant local variable."""
    return await call_upstream(
        tool_name=_CONSTANT_CREATE,
        payload=omit_none(
            ownerApplicationServiceId=applicationServiceId,
            applicationServiceElementId=applicationServiceElementId,
            operandName=name,
            operand=str(value),
            operandType=operandType,
            jsonValue=json.dumps(value, ensure_ascii=False, separators=(",", ":")),
        ),
    )


async def update_variable_assignment(
    guid: str,
    applicationServiceId: str,
    configuration: dict[str, Any],
):
    """Update a local-variable assignment."""
    if not configuration:
        return failure("configuration must contain at least one field.")
    return await call_upstream(
        tool_name=_VARIABLE_UPDATE,
        payload={
            **configuration,
            "guid": guid,
            "ownerApplicationServiceId": applicationServiceId,
        },
    )


async def delete_variable_assignment(guid: str, applicationServiceId: str):
    """Delete a local-variable assignment."""
    return await call_upstream(
        tool_name=_VARIABLE_DELETE,
        payload={
            "guid": guid,
            "ownerApplicationServiceId": applicationServiceId,
        },
    )


async def set_application_service_condition(
    elementId: str,
    condition: dict[str, Any],
    applicationServiceId: str | None = None,
):
    """Convert a semantic condition tree to the upstream Query Builder contract."""
    try:
        query_builder = _query_builder_node(condition)
    except ValueError as exc:
        return failure(str(exc))
    return await configure_application_service_element(
        elementId,
        {
            "jsonValue": json.dumps(query_builder, ensure_ascii=False, separators=(",", ":")),
            "codeFlowConfigSave": "CONDITION_DATA",
        },
        applicationServiceId=applicationServiceId,
    )


READ_TOOLS = (
    list_application_service_element_values,
    get_application_service_element_value,
    list_variable_assignments,
    get_variable_assignment,
)
WRITE_TOOLS = (
    create_application_service_element_value,
    update_application_service_element_value,
    delete_application_service_element_value,
    reorder_application_service_element_values,
    bind_application_service_element_value,
    bind_application_service_element_value_to_enum,
    bind_application_service_element_value_to_system_enum,
    create_variable_assignment,
    create_application_service_set_value,
    create_constant_variable_assignment,
    update_variable_assignment,
    delete_variable_assignment,
    set_application_service_condition,
)
