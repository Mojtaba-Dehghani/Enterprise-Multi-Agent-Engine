"""Element-aware value inspection and mutation orchestration.

The public tools in this module deliberately hide the upstream CRUD choreography.
Agents describe the desired bindings once; the registry decides whether the element
needs DTO sync, connector initialization, set-value expansion, or no value calls.
"""
from __future__ import annotations

import json
from typing import Any

from core.payloads import list_query_payload, omit_none
from core.upstream import call_upstream
from features.application_service.bindings import _SOURCE_OPERAND_TYPE
from features.application_service.contracts import (
    AutoMapPolicy,
    ElementValueBindingInput,
    ElementValueSourceInput,
    ManualElementValueInput,
    SetValueType,
)
from features.application_service.element_registry import (
    ElementDescriptor,
    load_element_registry,
)
from features.application_service.graph import get_application_service_graph
from features.application_service.support import (
    created_guid,
    failure,
    require_id,
    upstream_item,
    upstream_items,
)

_ELEMENT_GET = "applicationServiceElement_get"
_ELEMENT_UPDATE = "applicationServiceElement_update"
_VALUE_LIST = "applicationServiceElementValue_list"
_VALUE_CREATE = "applicationServiceElementValue_create"
_VALUE_UPDATE = "applicationServiceElementValue_update"
_VALUE_SYNC = "applicationServiceElement_valueSync"
_VALUE_SYNC_BASE_DTO = "applicationServiceElement_valueSyncBaseDto"
_VALUE_AUTO_MAP = "applicationServiceElement_valueAutoMap"
_VALUE_INITIALIZE_CONNECTOR = (
    "applicationServiceElementValue_initializeConnectorParameters"
)
_VALUE_SET = "applicationServiceElementValue_setValueCreate"
_VALUE_COMMON_CONSTANTS = "applicationServiceElementValue_getCommonConstants"
_OUTPUT_VALUE_SYNC = "applicationServiceElement_outputValueSync"
_VARIABLE_CREATE = "variableAssignment_create"
_VARIABLE_UPDATE = "variableAssignment_update"

_SOURCE_ALIASES = {
    "CONSTANT": "CONSTANT_VALUE",
    "CONTEXT": "USER_CONTEXT",
    "ELEMENT_OUTPUT": "LOCAL_VARIABLE",
}

_CONFIGURATION_ALIASES = {
    "applicationServiceId": (
        "applicationServiceId",
        "systemApplicationServiceId",
        "systemApplicationserviceId",
        "remoteApplicationServiceId",
    ),
    "entityMethodId": ("entityMethodId",),
    "entityId": ("entityId", "systemEntityId"),
    "dtoId": ("dtoId",),
    "localVariableDtoPropertyId": ("localVariableDtoPropertyId",),
    "leftVariableAssignmentId": (
        "leftVariableAssignmentId",
        "leftVariableAssignmentGuid",
    ),
    "propertyType": ("propertyType",),
    "setValueType": ("setValueType",),
}

_VALUE_IDENTITY_FIELDS = (
    "guid",
    "parameterKey",
    "connectorParameterDefinitionId",
    "dtoPropertyId",
    "systemDtoPropertyId",
    "entityPropertyId",
    "entityMethodInputId",
    "specificationMethodInputId",
    "englishName",
    "name",
    "propertyName",
    "dtoPropertyName",
    "methodInputName",
)


def _normalize(value: Any) -> str:
    return "".join(
        character
        for character in str(value or "").upper()
        if character.isalnum()
    )


def _has_next_page(response: dict[str, Any]) -> bool:
    queue: list[Any] = [response]
    while queue:
        value = queue.pop()
        if not isinstance(value, dict):
            continue
        if value.get("hasNext") is True:
            return True
        queue.extend(value.values())
    return False


async def _list_all_element_values(
    application_service_element_id: str,
) -> tuple[list[dict[str, Any]] | None, dict[str, Any] | None]:
    items: list[dict[str, Any]] = []
    page = 1
    while True:
        response = await call_upstream(
            tool_name=_VALUE_LIST,
            payload=list_query_payload(
                applicationServiceElementId=application_service_element_id,
                page=page,
                pageSize=500,
            ),
        )
        if not response.get("success"):
            return None, response
        items.extend(upstream_items(response))
        if not _has_next_page(response):
            return items, None
        page += 1


def _configuration(details: dict[str, Any]) -> dict[str, Any]:
    result = dict(details)
    raw_json = details.get("jsonValue")
    if isinstance(raw_json, str) and raw_json:
        try:
            decoded = json.loads(raw_json)
        except (TypeError, ValueError):
            decoded = None
        if isinstance(decoded, dict):
            result.update(decoded)
    return result


def _configuration_value(configuration: dict[str, Any], field: str) -> Any:
    aliases = _CONFIGURATION_ALIASES.get(field, (field,))
    normalized = {_normalize(key): value for key, value in configuration.items()}
    for alias in aliases:
        value = normalized.get(_normalize(alias))
        if value not in (None, ""):
            return value
    return None


def _configuration_changed(
    current: dict[str, Any],
    requested: dict[str, Any],
) -> bool:
    for field, expected in requested.items():
        if field == "codeFlowConfigSave":
            continue
        actual = _configuration_value(current, field)
        if actual == expected:
            continue
        if isinstance(actual, str) and isinstance(expected, str):
            if actual.casefold() == expected.casefold():
                continue
        return True
    return False


def _missing_configuration(
    descriptor: ElementDescriptor,
    configuration: dict[str, Any],
) -> list[str]:
    return [
        field
        for field in descriptor.value_strategy.configure_before_sync
        if _configuration_value(configuration, field) is None
    ]


async def _resolve_element(
    application_service_element_id: str,
    element_type: str | None,
) -> tuple[
    dict[str, Any] | None,
    ElementDescriptor | None,
    dict[str, Any] | None,
]:
    response = await call_upstream(
        tool_name=_ELEMENT_GET,
        payload={"guid": application_service_element_id},
    )
    details, error = upstream_item(response, "ApplicationService element")
    if error:
        return None, None, error
    assert details is not None
    registry, registry_error = await load_element_registry()
    if registry_error:
        return None, None, registry_error
    assert registry is not None
    identity: Any = (
        element_type
        or details.get("codeFlowElementTypeId")
        or details.get("elementTypeId")
        or details.get("codeFlowElementType")
        or details.get("elementType")
    )
    if isinstance(identity, dict):
        identity = (
            identity.get("guid")
            or identity.get("id")
            or identity.get("englishName")
            or identity.get("name")
        )
    descriptor = registry.resolve(str(identity or ""))
    if descriptor is None:
        return None, None, failure(
            "ApplicationService element type could not be resolved from the local registry."
        )
    return details, descriptor, None


def _required_value_overrides(details: dict[str, Any]) -> dict[str, bool]:
    configuration = _configuration(details)
    definitions = (
        configuration.get("connectorParameters")
        or configuration.get("connectorParameterDefinitions")
        or []
    )
    if not isinstance(definitions, list):
        return {}
    result: dict[str, bool] = {}
    for definition in definitions:
        if not isinstance(definition, dict):
            continue
        required = definition.get("isRequired")
        if required is None:
            required = definition.get("required")
        if required is None:
            required = definition.get("isMandatory")
        if required is None:
            nullability = definition.get("nullablity") or definition.get(
                "nullability"
            )
            if nullability is not None:
                required = str(nullability).upper() == "NOT_NULL"
        if required is None:
            continue
        if isinstance(required, str):
            required = required.strip().upper() in {"TRUE", "1", "YES", "REQUIRED"}
        for field in _VALUE_IDENTITY_FIELDS:
            identity = definition.get(field)
            if identity is not None:
                result[_normalize(identity)] = bool(required)
    return result


def _binding_status(
    item: dict[str, Any],
    required_overrides: dict[str, bool],
) -> dict[str, Any]:
    current_assignment_id = item.get("valueVariableAssignmentId")
    resumed_assignment_id = binding.get("resumeVariableAssignmentId")
    assignment_id = resumed_assignment_id or current_assignment_id
    required_override = next(
        (
            required_overrides[_normalize(item[field])]
            for field in _VALUE_IDENTITY_FIELDS
            if item.get(field) is not None
            and _normalize(item[field]) in required_overrides
        ),
        None,
    )
    required_known = item.get("nullablity") is not None or required_override is not None
    required = (
        required_override
        if required_override is not None
        else str(item.get("nullablity") or "").upper() == "NOT_NULL"
    )
    bound = bool(
        assignment_id
        or item.get("valueDtoPropertyId")
        or item.get("contextProperty") is not None
        or item.get("value") is not None
    )
    status = "BOUND" if bound else "UNBOUND"
    return {
        **item,
        "bindingStatus": status,
        "required": required,
        "requiredKnown": required_known,
    }


def _inspection_contract(
    application_service_element_id: str,
    descriptor: ElementDescriptor,
    details: dict[str, Any],
    values: list[dict[str, Any]],
) -> dict[str, Any]:
    required_overrides = _required_value_overrides(details)
    normalized_values = [
        _binding_status(item, required_overrides) for item in values
    ]
    configuration = _configuration(details)
    missing = _missing_configuration(descriptor, configuration)
    bound = sum(item["bindingStatus"] == "BOUND" for item in normalized_values)
    required_unbound = sum(
        item["required"] and item["bindingStatus"] == "UNBOUND"
        for item in normalized_values
    )
    return {
        "applicationServiceElementId": application_service_element_id,
        "elementType": descriptor.element_type,
        "valueStrategy": descriptor.value_strategy.to_public_contract(),
        "missingConfiguration": missing,
        "readyToInitialize": not missing,
        "summary": {
            "total": len(normalized_values),
            "bound": bound,
            "unbound": len(normalized_values) - bound,
            "requiredUnbound": required_unbound,
        },
        "values": normalized_values,
    }


async def inspect_application_service_element_values(
    applicationServiceElementId: str,
    elementType: str | None = None,
):
    """Inspect one element's value strategy and binding state without mutation."""
    details, descriptor, error = await _resolve_element(
        applicationServiceElementId,
        elementType,
    )
    if error:
        return error
    assert details is not None and descriptor is not None
    values, list_error = await _list_all_element_values(applicationServiceElementId)
    if list_error:
        return list_error
    assert values is not None
    return {
        "success": True,
        "data": _inspection_contract(
            applicationServiceElementId,
            descriptor,
            details,
            values,
        ),
    }


def _resolve_value(
    values: list[dict[str, Any]],
    binding: ElementValueBindingInput,
) -> dict[str, Any] | None:
    explicit_id = binding.get("elementValueId")
    selector = explicit_id or binding.get("target")
    normalized_selector = _normalize(selector)
    if not normalized_selector:
        return None
    return next(
        (
            item
            for item in values
            if any(
                _normalize(item.get(field)) == normalized_selector
                for field in _VALUE_IDENTITY_FIELDS
                if item.get(field) is not None
            )
        ),
        None,
    )


def _source_operand(source: ElementValueSourceInput) -> tuple[str, Any]:
    requested_type = str(source.get("type") or "").upper()
    canonical_type = _SOURCE_ALIASES.get(requested_type, requested_type)
    if canonical_type in {"CONSTANT_VALUE", "FORMULA"}:
        operand = source.get("value")
    else:
        operand = source.get("id")
    return canonical_type, operand


def _assignment_payload(
    *,
    source: ElementValueSourceInput,
    application_service_id: str,
    parent_element_id: str,
    assignment_name: str,
    assignment_english_name: str | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    canonical_type, operand = _source_operand(source)
    supported_operand_types = set(_SOURCE_OPERAND_TYPE.values())
    if canonical_type not in supported_operand_types:
        return None, f"Unsupported element value source: {canonical_type or 'EMPTY'}"
    if operand is None:
        return None, f"Source {canonical_type} requires value or id."
    if canonical_type == "CONSTANT_VALUE" and not isinstance(operand, str):
        operand = json.dumps(operand, ensure_ascii=False, separators=(",", ":"))
    path = source.get("path")
    if path is not None and not isinstance(path, str):
        path = json.dumps(path, ensure_ascii=False, separators=(",", ":"))
    return (
        omit_none(
            ownerApplicationServiceId=application_service_id,
            parentElementId=parent_element_id,
            operand=str(operand),
            parentOperand=source.get("parentId"),
            operandType=canonical_type,
            jsonValue=path,
            customOutputType=source.get("customOutputType"),
            builtInFunction=source.get("builtInFunction"),
            functionParameters=source.get("functionParameters"),
            defaultValue=source.get("defaultValue"),
            mappingGuid=source.get("mappingGuid"),
            operandParentDtoId=source.get("operandParentDtoId"),
            useExpression=source.get("useExpression"),
            typeCastingTargetType=source.get("typeCastingTargetType"),
            castingEnumId=source.get("castingEnumId"),
            castingNullability=source.get("castingNullability"),
            groupId=source.get("groupId"),
            conditionalJsonValue=source.get("conditionalJsonValue"),
            name=assignment_name,
            englishName=assignment_english_name,
        ),
        None,
    )


async def _apply_binding(
    *,
    item: dict[str, Any],
    binding: ElementValueBindingInput,
    application_service_id: str,
    parent_element_id: str,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    value_id = str(item.get("guid") or "")
    if not value_id:
        return None, failure("Resolved ApplicationService element value has no guid.")
    source = binding.get("source")
    if not isinstance(source, dict):
        return None, failure(f"Binding source is required for {value_id}.")
    assignment_name = binding.get("name") or f"AI_BINDING:{value_id}"
    payload, payload_error = _assignment_payload(
        source=source,
        application_service_id=application_service_id,
        parent_element_id=parent_element_id,
        assignment_name=assignment_name,
        assignment_english_name=binding.get("englishName"),
    )
    if payload_error:
        return None, failure(payload_error)
    assert payload is not None
    assignment_id = item.get("valueVariableAssignmentId")
    mutation = await call_upstream(
        tool_name=_VARIABLE_UPDATE if assignment_id else _VARIABLE_CREATE,
        payload={"guid": assignment_id, **payload} if assignment_id else payload,
    )
    if not mutation.get("success"):
        return None, mutation
    assignment_id = assignment_id or created_guid(mutation)
    if not assignment_id:
        return None, failure("Upstream did not return a VariableAssignment guid.")
    if str(item.get("valueVariableAssignmentId") or "") != str(assignment_id):
        assigned = await call_upstream(
            tool_name=_VALUE_UPDATE,
            payload={
                "guid": value_id,
                "valueVariableAssignmentId": assignment_id,
            },
        )
        if not assigned.get("success"):
            return None, {
                **assigned,
                "data": {
                    "variableAssignmentId": assignment_id,
                    "resumeVariableAssignmentId": assignment_id,
                    "resumeRequired": True,
                    "elementValueId": value_id,
                    "upstream": assigned.get("data"),
                },
            }
    return (
        {
            "elementValueId": value_id,
            "variableAssignmentId": str(assignment_id),
            "created": not bool(current_assignment_id or resumed_assignment_id),
            "resumed": bool(resumed_assignment_id),
        },
        None,
    )


async def _create_manual_values(
    *,
    application_service_element_id: str,
    descriptor: ElementDescriptor,
    values: list[dict[str, Any]],
    definitions: list[ManualElementValueInput],
) -> tuple[list[dict[str, Any]] | None, dict[str, Any] | None]:
    if definitions and not descriptor.value_strategy.supports_manual_items:
        return None, failure(
            f"{descriptor.element_type} does not support manual element values."
        )
    known_targets = {
        _normalize(item[field])
        for item in values
        for field in _VALUE_IDENTITY_FIELDS
        if item.get(field) is not None
    }
    for definition in definitions:
        selector = definition.get("target")
        if not selector:
            return None, failure(
                "Every manual element value requires a stable target selector."
            )
        normalized_selector = _normalize(selector)
        if normalized_selector in known_targets:
            continue
        payload = {
            key: value
            for key, value in definition.items()
            if key != "target" and value is not None
        }
        payload.setdefault("name", selector)
        payload.setdefault("englishName", selector)
        mutation = await call_upstream(
            tool_name=_VALUE_CREATE,
            payload={
                "applicationServiceElementId": application_service_element_id,
                "isActive": True,
                **payload,
            },
        )
        if not mutation.get("success"):
            return None, mutation
        known_targets.add(normalized_selector)
    if not definitions:
        return values, None
    return await _list_all_element_values(application_service_element_id)


async def configure_application_service_element_values(
    applicationServiceElementId: str,
    applicationServiceId: str | None = None,
    elementType: str | None = None,
    configuration: dict[str, Any] | None = None,
    configurationSteps: list[dict[str, Any]] | None = None,
    bindings: list[ElementValueBindingInput] | None = None,
    manualValues: list[ManualElementValueInput] | None = None,
    dtoId: str | None = None,
    setValueType: SetValueType | None = None,
    leftVariableAssignmentId: str | None = None,
    autoMapPolicy: AutoMapPolicy = "NEVER",
    refreshValues: bool = False,
):
    """Configure, initialize, and bind one element using its registry strategy.

    Each binding targets a value by guid, key, property guid, or English name.
    Use source ``id`` for DTO/local/entity/enum/context references and source
    ``value`` for CONSTANT or FORMULA. Send every desired binding in one call.
    """
    resolved, scope_error = require_id(
        applicationServiceId,
        "APPLICATION_SERVICE",
        "applicationServiceId",
    )
    if scope_error:
        return scope_error
    details, descriptor, resolve_error = await _resolve_element(
        applicationServiceElementId,
        elementType,
    )
    if resolve_error:
        return resolve_error
    assert details is not None and descriptor is not None
    strategy = descriptor.value_strategy
    mutations: list[dict[str, Any]] = []
    effective_configuration = _configuration(details)
    configuration_changed = False

    steps = [step for step in [configuration, *(configurationSteps or [])] if step]
    for step in steps:
        step_changed = _configuration_changed(effective_configuration, step)
        configuration_changed = configuration_changed or step_changed
        if step_changed:
            update = await call_upstream(
                tool_name=_ELEMENT_UPDATE,
                payload={
                    **step,
                    "guid": applicationServiceElementId,
                    "ownerApplicationServiceId": resolved,
                    "codeFlowElementTypeId": descriptor.guid,
                },
            )
            if not update.get("success"):
                return update
            mutations.append({"type": "CONFIGURE", "data": update.get("data")})
        effective_configuration.update(step)

    missing = _missing_configuration(descriptor, effective_configuration)
    if strategy.mode != "NONE" and missing:
        return failure(
            f"{descriptor.element_type} must be configured before value initialization: "
            f"{', '.join(missing)}"
        )

    values, list_error = await _list_all_element_values(applicationServiceElementId)
    if list_error:
        return list_error
    assert values is not None
    should_initialize = refreshValues or configuration_changed or not values

    if strategy.mode.startswith("SYNC_") and should_initialize:
        if strategy.mode == "SYNC_BASE_DTO" or (
            dtoId and strategy.supports_base_dto_sync
        ):
            if not dtoId:
                return failure("dtoId is required for SYNC_BASE_DTO.")
            sync_payload = {"guid": applicationServiceElementId, "dtoId": dtoId}
            sync_tool = _VALUE_SYNC_BASE_DTO
        else:
            sync_payload = {"guid": applicationServiceElementId}
            sync_tool = _VALUE_SYNC
        sync = await call_upstream(tool_name=sync_tool, payload=sync_payload)
        if not sync.get("success"):
            return sync
        mutations.append({"type": "SYNC", "data": sync.get("data")})
        values, list_error = await _list_all_element_values(
            applicationServiceElementId
        )
        if list_error:
            return list_error
        assert values is not None
    elif strategy.mode == "CONNECTOR_PARAMETERS" and not values:
        initialized = await call_upstream(
            tool_name=_VALUE_INITIALIZE_CONNECTOR,
            payload={"applicationServiceElementId": applicationServiceElementId},
        )
        if not initialized.get("success"):
            return initialized
        mutations.append(
            {"type": "INITIALIZE_CONNECTOR", "data": initialized.get("data")}
        )
        values, list_error = await _list_all_element_values(
            applicationServiceElementId
        )
        if list_error:
            return list_error
        assert values is not None
    elif strategy.mode == "SET_VALUE" and should_initialize:
        effective_set_type = setValueType or _configuration_value(
            effective_configuration,
            "setValueType",
        )
        if not effective_set_type:
            return failure("setValueType is required for SET_VALUE.")
        expanded = await call_upstream(
            tool_name=_VALUE_SET,
            payload=omit_none(
                applicationServiceElementId=applicationServiceElementId,
                applicationServiceId=resolved,
                variableAssignmentId=leftVariableAssignmentId
                or _configuration_value(
                    effective_configuration,
                    "leftVariableAssignmentId",
                ),
                setValueType=str(effective_set_type),
            ),
        )
        if not expanded.get("success"):
            return expanded
        mutations.append({"type": "SET_VALUE", "data": expanded.get("data")})
        values, list_error = await _list_all_element_values(
            applicationServiceElementId
        )
        if list_error:
            return list_error
        assert values is not None

    values, manual_error = await _create_manual_values(
        application_service_element_id=applicationServiceElementId,
        descriptor=descriptor,
        values=values,
        definitions=manualValues or [],
    )
    if manual_error:
        return manual_error
    assert values is not None

    if autoMapPolicy == "EXACT_COMPATIBLE":
        if strategy.auto_map_policy != "EXACT_COMPATIBLE":
            return failure(
                f"Safe auto-map is not supported for {descriptor.element_type}."
            )
        auto_map = await call_upstream(
            tool_name=_VALUE_AUTO_MAP,
            payload={"guid": applicationServiceElementId},
        )
        if not auto_map.get("success"):
            return auto_map
        mutations.append({"type": "AUTO_MAP", "data": auto_map.get("data")})
        values, list_error = await _list_all_element_values(
            applicationServiceElementId
        )
        if list_error:
            return list_error
        assert values is not None

    applied_bindings: list[dict[str, Any]] = []
    binding_plan: list[
        tuple[ElementValueBindingInput, dict[str, Any], str | None]
    ] = []
    for binding in bindings or []:
        item = _resolve_value(values, binding)
        selector = binding.get("elementValueId") or binding.get("target")
        if item is None:
            return failure(f"Element value target could not be resolved: {selector}")
        source = binding.get("source") or {}
        canonical_source, _ = _source_operand(source)
        if canonical_source not in strategy.supported_sources:
            return failure(
                f"{canonical_source} is not supported by {descriptor.element_type}."
            )
        _, payload_error = _assignment_payload(
            source=source,
            application_service_id=resolved,
            parent_element_id=applicationServiceElementId,
            assignment_name=binding.get("name") or f"AI_BINDING:{item.get('guid')}",
            assignment_english_name=binding.get("englishName"),
        )
        if payload_error:
            return failure(payload_error)
        binding_plan.append((binding, item, selector))

    for binding, item, selector in binding_plan:
        applied, binding_error = await _apply_binding(
            item=item,
            binding=binding,
            application_service_id=resolved,
            parent_element_id=applicationServiceElementId,
        )
        if binding_error:
            error_data = binding_error.get("data")
            if not isinstance(error_data, dict):
                error_data = {"upstream": error_data}
            return {
                **binding_error,
                "data": {
                    **error_data,
                    "completedBindings": applied_bindings,
                    "failedTarget": selector,
                },
            }
        assert applied is not None
        applied_bindings.append(applied)
        item["valueVariableAssignmentId"] = applied["variableAssignmentId"]

    if bindings:
        values, list_error = await _list_all_element_values(
            applicationServiceElementId
        )
        if list_error:
            return list_error
        assert values is not None

    graph = await get_application_service_graph(resolved)
    if not graph.get("success"):
        return graph
    inspection = _inspection_contract(
        applicationServiceElementId,
        descriptor,
        effective_configuration,
        values,
    )
    return {
        "success": True,
        "data": {
            **inspection,
            "mutations": mutations,
            "bindings": applied_bindings,
            "graph": graph.get("data"),
        },
    }


async def list_application_service_element_value_common_constants(
    applicationServiceElementValueId: str | None = None,
    castingConvertType: str = "APPLICATIONSERVICE_ELEMENT_VALUE",
    standardType: str | None = None,
    propertyType: str | None = None,
    propertyId: str | None = None,
    nullablity: str | None = None,
):
    """List backend-approved constants compatible with one target value type."""
    return await call_upstream(
        tool_name=_VALUE_COMMON_CONSTANTS,
        payload=list_query_payload(
            applicationserviceElementValueId=applicationServiceElementValueId,
            castingConvertType=castingConvertType,
            standardType=standardType,
            propertyType=propertyType,
            propertyId=propertyId,
            nullablity=nullablity,
            page=1,
            pageSize=200,
        ),
    )


async def sync_application_service_output_values(
    applicationServiceId: str | None = None,
):
    """Synchronize the selected service's output values for no-return flows."""
    resolved, error = require_id(
        applicationServiceId,
        "APPLICATION_SERVICE",
        "applicationServiceId",
    )
    if error:
        return error
    mutation = await call_upstream(
        tool_name=_OUTPUT_VALUE_SYNC,
        payload={"applicationServiceId": resolved},
    )
    if not mutation.get("success"):
        return mutation
    graph = await get_application_service_graph(resolved)
    if not graph.get("success"):
        return graph
    return {
        "success": True,
        "data": {
            "mutation": mutation.get("data"),
            "graph": graph.get("data"),
        },
    }


READ_TOOLS = (
    inspect_application_service_element_values,
    list_application_service_element_value_common_constants,
)
WRITE_TOOLS = (
    configure_application_service_element_values,
    sync_application_service_output_values,
)
