"""Specialized builders for SystemApplicationService and LIST_SYSTEM_ENTITY."""
from __future__ import annotations

from typing import Any

from features.application_service.graph import (
    create_application_service_element,
)
from features.application_service.support import failure, require_id
from features.application_service.system_catalog import get_system_application_service
from features.application_service.value_orchestration import (
    configure_application_service_element_values,
)


def _result_element_id(response: dict[str, Any]) -> str | None:
    value = response.get("data")
    if isinstance(value, dict) and value.get("elementId"):
        return str(value["elementId"])
    return None


def _semantic_bindings(
    input_values: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    if not input_values:
        return []
    result: list[dict[str, Any]] = []
    for selector, binding in input_values.items():
        if not isinstance(binding, dict):
            continue
        source = binding.get("source")
        if isinstance(source, dict):
            semantic_source = dict(source)
        else:
            source_type = str(source or "")
            semantic_source = {
                "type": source_type,
                "id": (
                    binding.get("contextKey")
                    if source_type in {"CONTEXT", "USER_CONTEXT"}
                    else binding.get("sourceId")
                ),
                "value": (
                    binding.get("formula")
                    if source_type == "FORMULA"
                    else binding.get("value")
                ),
            }
            optional_fields = {
                "parentId": "parentSourceId",
                "path": "path",
                "customOutputType": "customOutputType",
                "builtInFunction": "builtInFunction",
                "functionParameters": "functionParameters",
                "defaultValue": "defaultValue",
                "mappingGuid": "mappingGuid",
                "operandParentDtoId": "operandParentDtoId",
                "useExpression": "useExpression",
                "typeCastingTargetType": "typeCastingTargetType",
                "castingEnumId": "castingEnumId",
                "castingNullability": "castingNullability",
                "groupId": "groupId",
                "conditionalJsonValue": "conditionalJsonValue",
            }
            for target, legacy in optional_fields.items():
                if binding.get(legacy) is not None:
                    semantic_source[target] = binding[legacy]
        result.append({"target": selector, "source": semantic_source})
    return result


async def add_system_application_service_call(
    systemApplicationServiceId: str,
    applicationServiceId: str | None = None,
    parentElementId: str | None = None,
    placementInParent: str | None = None,
    elementName: str | None = None,
    outputVariableName: str | None = None,
    inputValues: dict[str, Any] | None = None,
):
    """Add, configure, dependency-wire, and sync a SystemApplicationService call."""
    resolved, scope_error = require_id(
        applicationServiceId,
        "APPLICATION_SERVICE",
        "applicationServiceId",
    )
    if scope_error:
        return scope_error
    details = await get_system_application_service(systemApplicationServiceId)
    if not details.get("success"):
        return details
    detail_value = details.get("data")
    service = detail_value.get("applicationService", {}) if isinstance(detail_value, dict) else {}
    variable_name = outputVariableName or service.get("englishName") or service.get("name")
    element_name = elementName or service.get("name") or service.get("englishName")
    created = await create_application_service_element(
        "SystemApplicationservice",
        applicationServiceId=resolved,
        parentElementId=parentElementId,
        placementInParent=placementInParent,
        name=element_name,
        description=service.get("description"),
        configuration={
            "systemApplicationServiceId": systemApplicationServiceId,
            "codeFlowConfigSave": "APP_SERVICE_DATA",
        },
    )
    if not created.get("success"):
        return created
    element_id = _result_element_id(created)
    if not element_id:
        return created
    configured = await configure_application_service_element_values(
        applicationServiceElementId=element_id,
        applicationServiceId=resolved,
        elementType="SYSTEM_APPLICATION_SERVICE",
        configuration={
            "localVariableName": service.get("name") or variable_name,
            "localVariableEnglishName": variable_name,
            "codeFlowConfigSave": "LOCAL_VARIABLE_DATA",
        },
        bindings=_semantic_bindings(inputValues),
    )
    if not configured.get("success"):
        return configured
    return configured


async def add_list_system_entity_call(
    systemApplicationServiceId: str,
    systemEntityId: str | None = None,
    applicationServiceId: str | None = None,
    parentElementId: str | None = None,
    placementInParent: str | None = None,
    elementName: str | None = None,
    outputVariableName: str | None = None,
    pagingConfiguration: dict[str, Any] | None = None,
    dynamicPaging: bool = False,
    dynamicSorting: bool = False,
    inputValues: dict[str, Any] | None = None,
):
    """Add the independent LIST_SYSTEM_ENTITY element and synchronize its inputs."""
    resolved, scope_error = require_id(
        applicationServiceId,
        "APPLICATION_SERVICE",
        "applicationServiceId",
    )
    if scope_error:
        return scope_error
    details = await get_system_application_service(systemApplicationServiceId)
    if not details.get("success"):
        return details
    detail_value = details.get("data")
    service = detail_value.get("applicationService", {}) if isinstance(detail_value, dict) else {}
    resolved_system_entity_id = systemEntityId or service.get("systemEntityId")
    if not resolved_system_entity_id:
        return failure("systemEntityId is required for LIST_SYSTEM_ENTITY.")
    variable_name = outputVariableName or service.get("englishName") or service.get("name")
    created = await create_application_service_element(
        "LIST_SYSTEM_ENTITY",
        applicationServiceId=resolved,
        parentElementId=parentElementId,
        placementInParent=placementInParent,
        name=elementName or service.get("name") or "ListSystemEntity",
        configuration={
            "entityId": resolved_system_entity_id,
            "applicationServiceId": systemApplicationServiceId,
            "codeFlowConfigSave": "APP_SERVICE_DATA",
        },
    )
    if not created.get("success"):
        return created
    element_id = _result_element_id(created)
    if not element_id:
        return created
    return await configure_application_service_element_values(
        applicationServiceElementId=element_id,
        applicationServiceId=resolved,
        elementType="LIST_SYSTEM_ENTITY",
        configurationSteps=[
            {
                "localVariableName": service.get("name") or variable_name,
                "localVariableEnglishName": variable_name,
                "codeFlowConfigSave": "LOCAL_VARIABLE_DATA",
            },
            {
                **(pagingConfiguration or {}),
                "hasPaging": bool(pagingConfiguration),
                "hasDynamicPaging": dynamicPaging,
                "hasDynamicSorting": dynamicSorting,
                "codeFlowConfigSave": "PAGING_DATA",
            },
        ],
        bindings=_semantic_bindings(inputValues),
    )


WRITE_TOOLS = (
    add_system_application_service_call,
    add_list_system_entity_call,
)
