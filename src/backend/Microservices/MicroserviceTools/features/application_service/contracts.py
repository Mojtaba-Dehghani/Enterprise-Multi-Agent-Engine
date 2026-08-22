"""Public and upstream-boundary contracts for ApplicationService tools."""
from __future__ import annotations

from typing import Any, Literal, TypedDict

ApplicationServiceType = Literal["ENTITY_BASED", "CUSTOM"]
ServiceType = Literal["MUTATION", "QUERY"]
SynchronizationType = Literal["SYNC", "ASYNC"]
HaveApi = Literal["HAVE", "HAVE_NOT"]
EnumType = Literal["DEFAULT", "CATEGORY", "WORKFLOW_RESULT", "CASE_RESULT"]
ValueSource = Literal[
    "INPUT_DTO",
    "OUTPUT_DTO",
    "LOCAL_VARIABLE",
    "CONSTANT",
    "CONSTANT_VALUE",
    "FORMULA",
    "ENTITY_PROPERTY",
    "ELEMENT_OUTPUT",
    "CONTEXT",
    "USER_CONTEXT",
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
]
AutoMapPolicy = Literal["NEVER", "EXACT_COMPATIBLE"]
SetValueType = Literal["TOTAL", "PARTIAL"]


class ElementValueSourceInput(TypedDict, total=False):
    type: ValueSource
    id: str
    value: Any
    parentId: str
    path: str | list[dict[str, Any]]
    customOutputType: str
    builtInFunction: str
    functionParameters: str
    defaultValue: str
    mappingGuid: str
    operandParentDtoId: str
    useExpression: bool
    typeCastingTargetType: str
    castingEnumId: str
    castingNullability: str
    groupId: str
    conditionalJsonValue: str


class ElementValueBindingInput(TypedDict, total=False):
    elementValueId: str
    target: str
    source: ElementValueSourceInput
    resumeVariableAssignmentId: str
    name: str
    englishName: str


class ManualElementValueInput(TypedDict, total=False):
    target: str
    connectorParameterDefinitionId: str
    parameterKey: str
    name: str
    englishName: str
    description: str
    dtoPropertyId: str
    systemDtoPropertyId: str
    entityPropertyId: str
    entityMethodInputId: str
    jsonValue: str
    order: int


class EnumItemInput(TypedDict, total=False):
    showingName: str
    systemName: str
    value: int
    guid: str


class ElementConfiguration(TypedDict, total=False):
    """Open contract: the upstream element catalog owns available fields."""

    name: str
    description: str
    jsonValue: str
    status: str
    values: list[dict[str, Any]]
