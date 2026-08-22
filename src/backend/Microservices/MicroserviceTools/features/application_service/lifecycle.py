"""ApplicationService lifecycle with minimal business-facing inputs."""
from __future__ import annotations

from typing import Any

from core.create_envelope import with_created_resource
from core.payloads import list_query_payload, omit_none
from core.upstream import call_upstream
from features.application_service.contracts import HaveApi, ServiceType, SynchronizationType
from features.application_service.support import (
    created_guid,
    failure,
    public_application_service_contract,
    upstream_item,
)

_LIST = "applicationService_list"
_GET = "applicationService_get"
_CREATE = "applicationServiceCustom_create"
_UPDATE = "applicationService_update"
_DELETE = "applicationService_delete"


async def list_application_services(
    microserviceId: str | None = None,
    entityId: str | None = None,
    apiGroupId: str | None = None,
    name: str | None = None,
    englishName: str | None = None,
    page: int | None = None,
    pageSize: int | None = None,
):
    """List ApplicationServices using explicit filters; no active scope is required."""
    response = await call_upstream(
        tool_name=_LIST,
        payload=list_query_payload(
            microserviceId=microserviceId,
            entityId=entityId,
            apiGroupId=apiGroupId,
            name=name,
            englishName=englishName,
            page=page,
            pageSize=pageSize,
        ),
    )
    return public_application_service_contract(response)


async def get_application_service(guid: str):
    """Get one ApplicationService and its DTO metadata."""
    response = await call_upstream(tool_name=_GET, payload={"guid": guid})
    return public_application_service_contract(response)


async def create_entity_based_application_service(
    name: str,
    englishName: str,
    entityId: str,
    microServiceId: str | None = None,
    description: str | None = None,
    serviceType: ServiceType = "MUTATION",
    synchronizationType: SynchronizationType = "SYNC",
    haveApi: HaveApi = "HAVE",
):
    """Create an entity-based ApplicationService; API exposure defaults to enabled."""
    payload = omit_none(
        name=name,
        englishName=englishName,
        accessTitle=name,
        accessEnglishName=englishName,
        entityId=entityId,
        microServiceId=microServiceId,
        description=description,
        serviceType=serviceType,
        synchronizationType=synchronizationType,
        haveApi=haveApi,
        operationType="ENTITY_BASED",
        bypassUnderscorePolicy=True,
    )
    result = await call_upstream(tool_name=_CREATE, payload=payload)
    guid = created_guid(result)
    return with_created_resource(result, "application_service", guid) if guid else result


async def create_custom_application_service(
    name: str,
    englishName: str,
    apiGroupId: str,
    microServiceId: str | None = None,
    description: str | None = None,
    serviceType: ServiceType = "MUTATION",
    synchronizationType: SynchronizationType = "SYNC",
    haveApi: HaveApi = "HAVE_NOT",
):
    """Create a general ApplicationService; API exposure defaults to disabled."""
    payload = omit_none(
        name=name,
        englishName=englishName,
        accessTitle=name,
        accessEnglishName=englishName,
        apiGroupId=apiGroupId,
        microServiceId=microServiceId,
        description=description,
        serviceType=serviceType,
        synchronizationType=synchronizationType,
        haveApi=haveApi,
        operationType="CUSTOM",
        bypassUnderscorePolicy=True,
    )
    result = await call_upstream(tool_name=_CREATE, payload=payload)
    guid = created_guid(result)
    return with_created_resource(result, "application_service", guid) if guid else result


async def update_application_service(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    description: str | None = None,
    synchronizationType: SynchronizationType | None = None,
    accessTitle: str | None = None,
    accessEnglishName: str | None = None,
):
    """Partially update an ApplicationService while preserving required fields."""
    changes = {
        "name": name,
        "englishName": englishName,
        "description": description,
        "synchronizationType": synchronizationType,
        "accessTitle": accessTitle,
        "accessEnglishName": accessEnglishName,
    }
    if all(value is None for value in changes.values()):
        return failure("At least one ApplicationService field must be changed.")

    current_response = await call_upstream(tool_name=_GET, payload={"guid": guid})
    current, error = upstream_item(current_response, "ApplicationService")
    if error:
        return error
    assert current is not None

    payload: dict[str, Any] = {"guid": guid}
    for field, replacement in changes.items():
        value = current.get(field) if replacement is None else replacement
        if value is not None:
            payload[field] = value
    for field in (
        "outputDtoCollectionType",
        "authenticationType",
        "outputDtoId",
        "inputDtoId",
        "injectionLevel",
        "accessModifier",
        "graphQLIgnore",
        "serviceLogModel",
        "consumeApiModel",
        "outputPropertyId",
        "outputPropertyType",
        "operationWithDependecy",
        "haveExportApi",
        "icon",
        "applicationServiceViewType",
    ):
        if current.get(field) is not None:
            payload[field] = current[field]
    if not payload.get("name") or not payload.get("englishName"):
        return failure("Current ApplicationService is missing name or englishName.")
    return await call_upstream(tool_name=_UPDATE, payload=payload)


async def delete_application_service(
    guid: str,
    deleteWithDependency: bool = False,
):
    """Delete an ApplicationService without cascading unless explicitly requested."""
    return await call_upstream(
        tool_name=_DELETE,
        payload={"guid": guid, "deleteWithDependency": deleteWithDependency},
    )


READ_TOOLS = (list_application_services, get_application_service)
WRITE_TOOLS = (
    create_entity_based_application_service,
    create_custom_application_service,
    update_application_service,
    delete_application_service,
)
