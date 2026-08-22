"""Domain entity lifecycle tools."""
from __future__ import annotations

from core.create_envelope import create_guid_from_upstream_data, with_created_resource
from core.payloads import list_query_payload, omit_none
from core.upstream import call_upstream
from features.entity.contracts import EntityKind, HaveHistoryLog, HaveOperationLog
from features.entity.support import failure, item_or_error, keep

_LIST = "entity_list"
_GET = "entity_get"
_CREATE = "entity_create"
_UPDATE = "entity_update"
_DELETE = "entity_delete"


async def list_entities(
    microServiceId: str | None = None,
    parentId: str | None = None,
    name: str | None = None,
    englishName: str | None = None,
    page: int | None = None,
    pageSize: int | None = None,
):
    """List entities. Read-only; all filters are optional."""
    payload = list_query_payload(
        microServiceId=microServiceId,
        parentId=parentId,
        name=name,
        englishName=englishName,
        page=page,
        pageSize=pageSize,
    )
    return await call_upstream(tool_name=_LIST, payload=payload)


async def get_entity(guid: str):
    """Get entity metadata by GUID. Read-only."""
    return await call_upstream(tool_name=_GET, payload={"guid": guid})


async def create_entity(
    name: str,
    englishName: str,
    microserviceId: str | None = None,
    description: str | None = None,
    entityKind: EntityKind = "STANDARD",
):
    """Create an aggregate-root entity from minimal business input.

    The request context supplies the microservice. The backend creates the
    bounded context, acronym, and remaining defaults.
    """
    payload = omit_none(
        name=name,
        englishName=englishName,
        microserviceId=microserviceId,
        description=description,
        entityKind=entityKind,
    )
    result = await call_upstream(tool_name=_CREATE, payload=payload)
    guid = create_guid_from_upstream_data(result)
    if guid:
        return with_created_resource(result, "entity", guid)
    return result


async def update_entity(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    description: str | None = None,
    iconName: str | None = None,
    haveHistoryLog: HaveHistoryLog | None = None,
    haveOperationLog: HaveOperationLog | None = None,
):
    """Update requested entity fields while preserving omitted values."""
    changes = (
        name,
        englishName,
        description,
        iconName,
        haveHistoryLog,
        haveOperationLog,
    )
    if all(value is None for value in changes):
        return failure("At least one entity field must be changed.")

    response = await call_upstream(tool_name=_GET, payload={"guid": guid})
    current, error = item_or_error(response, resource_name="entity")
    if error:
        return error
    assert current is not None

    payload = omit_none(
        guid=guid,
        name=keep(current, "name", name),
        englishName=keep(current, "englishName", englishName),
        tableName=current.get("tableName"),
        description=keep(current, "description", description),
        iconName=keep(current, "iconName", iconName),
        entityKind=current.get("entityKind"),
        haveHistoryLog=keep(current, "haveHistoryLog", haveHistoryLog),
        haveOperationLog=keep(current, "haveOperationLog", haveOperationLog),
        acronym=current.get("acronym"),
    )
    if not payload.get("name") or not payload.get("englishName"):
        return failure("Current entity is missing name or englishName.")
    return await call_upstream(tool_name=_UPDATE, payload=payload)


async def delete_entity(guid: str):
    """Delete one entity; dependencies are never cascade-deleted."""
    return await call_upstream(tool_name=_DELETE, payload={"guid": guid})


TOOLS = (
    list_entities,
    get_entity,
    create_entity,
    update_entity,
    delete_entity,
)
