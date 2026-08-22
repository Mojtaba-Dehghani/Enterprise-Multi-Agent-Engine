"""Read-only SystemApplicationService, SystemDTO, and SystemEnum catalogs."""
from __future__ import annotations

import asyncio
from typing import Any

from core.payloads import list_query_payload
from core.upstream import call_upstream
from features.application_service.support import (
    public_application_service_contract,
    upstream_item,
    upstream_items,
)

_SYSTEM_SERVICE_LIST = "systemApplicationService_list"
_SYSTEM_SERVICE_GET = "systemApplicationService_get"
_SYSTEM_DTO_GET = "systemDataTransferObject_get"
_SYSTEM_DTO_PROPERTY_LIST = "systemDataTransferObjectProperty_list"


def _typed_property_tree(properties: list[dict[str, Any]]) -> list[dict[str, Any]]:
    nodes: dict[str, dict[str, Any]] = {}
    roots: list[dict[str, Any]] = []
    for index, item in enumerate(properties):
        key = str(item.get("guid") or item.get("id") or index)
        nodes[key] = {**item, "children": []}

    for index, item in enumerate(properties):
        key = str(item.get("guid") or item.get("id") or index)
        node = nodes[key]
        parent_id = next(
            (
                item.get(name)
                for name in ("parentId", "parentGuid", "parentPropertyId", "ownerPropertyId")
                if item.get(name)
            ),
            None,
        )
        parent = nodes.get(str(parent_id)) if parent_id else None
        if parent is None:
            roots.append(node)
        else:
            parent["children"].append(node)
    return roots


def _has_next_page(response: dict[str, Any]) -> bool:
    values: list[Any] = [response]
    while values:
        value = values.pop()
        if not isinstance(value, dict):
            continue
        if "hasNext" in value:
            return value["hasNext"] is True
        values.extend(value.values())
    return False


async def _load_system_dto_properties(
    dto_id: str,
) -> tuple[list[dict[str, Any]] | None, dict[str, Any] | None]:
    properties: list[dict[str, Any]] = []
    page = 1
    while True:
        response = await call_upstream(
            tool_name=_SYSTEM_DTO_PROPERTY_LIST,
            payload=list_query_payload(
                ownerSystemDTOId=dto_id,
                page=page,
                pageSize=200,
            ),
        )
        if not response.get("success"):
            return None, response
        properties.extend(upstream_items(response))
        if not _has_next_page(response):
            return properties, None
        page += 1


async def list_system_application_services(
    name: str | None = None,
    englishName: str | None = None,
    systemEntityId: str | None = None,
    applicationServiceTypes: list[str] | None = None,
    entityBasedServiceTypes: list[str] | None = None,
    page: int | None = None,
    pageSize: int | None = None,
):
    """List platform-managed SystemApplicationServices with catalog filters."""
    payload = list_query_payload(
        name=name,
        englishName=englishName,
        systemEntityId=systemEntityId,
        operationTypeList=applicationServiceTypes,
        entityBasedOperationList=entityBasedServiceTypes,
        page=page,
        pageSize=pageSize,
    )
    response = await call_upstream(tool_name=_SYSTEM_SERVICE_LIST, payload=payload)
    return public_application_service_contract(response)


async def _system_dto_contract(
    dto_id: str | None,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    if not dto_id or str(dto_id).replace("-", "").strip("0") == "":
        return None, None
    dto_response, properties_result = await asyncio.gather(
        call_upstream(tool_name=_SYSTEM_DTO_GET, payload={"guid": dto_id}),
        _load_system_dto_properties(dto_id),
    )
    dto, dto_error = upstream_item(dto_response, "SystemDataTransferObject")
    if dto_error:
        return None, dto_error
    properties, properties_error = properties_result
    if properties_error:
        return None, properties_error
    assert properties is not None
    return (
        {
            "dto": dto,
            "properties": properties,
            "propertyTree": _typed_property_tree(properties),
        },
        None,
    )


async def get_system_application_service(guid: str):
    """Get full SystemApplicationService metadata and typed input/output contracts."""
    response = await call_upstream(tool_name=_SYSTEM_SERVICE_GET, payload={"guid": guid})
    service, error = upstream_item(response, "SystemApplicationService")
    if error:
        return error
    assert service is not None
    input_result, output_result = await asyncio.gather(
        _system_dto_contract(service.get("inputDtoId")),
        _system_dto_contract(service.get("outputDtoId")),
    )
    input_contract, input_error = input_result
    output_contract, output_error = output_result
    if input_error:
        return input_error
    if output_error:
        return output_error
    return {
        "success": True,
        "data": {
            "applicationService": public_application_service_contract(service),
            "inputContract": input_contract,
            "outputContract": output_contract,
        },
    }


async def get_system_data_transfer_object(guid: str):
    """Get one platform-managed SystemDTO and its typed property tree."""
    contract, error = await _system_dto_contract(guid)
    if error:
        return error
    return {"success": True, "data": contract}


READ_TOOLS = (
    list_system_application_services,
    get_system_application_service,
    get_system_data_transfer_object,
)
