"""Input/output DataTransferObject property lifecycle."""
from __future__ import annotations

from typing import Any

from core.payloads import list_query_payload
from core.upstream import call_upstream
from features.application_service.support import failure, upstream_item

_LIST = "dataTransferObjectProperty_list"
_GET = "dataTransferObjectProperty_get"
_CREATE = "dataTransferObjectProperty_create"
_UPDATE = "dataTransferObjectProperty_update"
_DELETE = "dataTransferObjectProperty_delete"


async def list_application_service_dto_properties(
    dataTransferObjectId: str,
    page: int | None = None,
    pageSize: int | None = None,
):
    """List typed properties of an ApplicationService input/output DTO."""
    return await call_upstream(
        tool_name=_LIST,
        payload=list_query_payload(
            dtoId=dataTransferObjectId,
            page=page,
            pageSize=pageSize,
        ),
    )


async def get_application_service_dto_property(guid: str):
    """Get one DTO property."""
    return await call_upstream(tool_name=_GET, payload={"guid": guid})


async def create_application_service_dto_property(
    applicationServiceId: str,
    dataTransferObjectId: str,
    name: str,
    englishName: str,
    dtoPropertyType: str = "CUSTOM",
    propertyType: str = "CUSTOM",
    customPropertyType: str | None = "string",
    collectionType: str = "SINGLE",
    nullability: str = "NULL",
    isSecure: str = "NO_SECURE",
    configuration: dict[str, Any] | None = None,
):
    """Create one input/output DTO property from minimal naming input."""
    return await call_upstream(
        tool_name=_CREATE,
        payload={
            **(configuration or {}),
            "applicationServiceId": applicationServiceId,
            "ownerDtoId": dataTransferObjectId,
            "name": name,
            "englishName": englishName,
            "dtoPropertyType": dtoPropertyType,
            "propertyType": propertyType,
            "customPropertyType": (
                customPropertyType
                if propertyType == "CUSTOM"
                else (configuration or {}).get("customPropertyType")
            ),
            "collectionType": collectionType,
            "nullability": nullability,
            "isSecure": isSecure,
        },
    )


async def update_application_service_dto_property(
    guid: str,
    applicationServiceId: str,
    configuration: dict[str, Any],
):
    """Update a DTO property using its type-specific upstream fields."""
    if not configuration:
        return failure("configuration must contain at least one field.")
    current_response = await call_upstream(tool_name=_GET, payload={"guid": guid})
    current, error = upstream_item(current_response, "DTO property")
    if error:
        return error
    assert current is not None
    payload = {
        **configuration,
        "guid": guid,
        "applicationServiceId": applicationServiceId,
    }
    payload.setdefault("isSecure", current.get("isSecure") or "NO_SECURE")
    payload.setdefault("nullability", current.get("nullability") or "NULL")
    return await call_upstream(
        tool_name=_UPDATE,
        payload=payload,
    )


async def delete_application_service_dto_property(
    guid: str,
    applicationServiceId: str,
    withDependency: bool = False,
):
    """Delete one DTO property."""
    return await call_upstream(
        tool_name=_DELETE,
        payload={
            "guid": guid,
            "applicationServiceId": applicationServiceId,
            "withDependency": withDependency,
        },
    )


READ_TOOLS = (
    list_application_service_dto_properties,
    get_application_service_dto_property,
)
WRITE_TOOLS = (
    create_application_service_dto_property,
    update_application_service_dto_property,
    delete_application_service_dto_property,
)
