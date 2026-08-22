"""Standard entity-property lifecycle tools."""
from __future__ import annotations

from core.payloads import list_query_payload, omit_none
from core.upstream import call_upstream
from features.entity.contracts import PropertyType, StandardType
from features.entity.support import (
    failure,
    item_or_error,
    keep,
    required_nullability,
    resolve_entity_id,
)

_LIST = "entityValueObjectProperty_list"
_GET = "entityValueObjectProperty_get"
_CREATE = "entityValueObjectProperty_create"
_UPDATE = "entityValueObjectProperty_update"
_DELETE = "entityValueObjectProperty_delete"
_STANDARD = "STANDARD"


async def list_entity_properties(
    entityId: str | None = None,
    name: str | None = None,
    englishName: str | None = None,
    standardType: StandardType | None = None,
    propertyType: PropertyType = _STANDARD,
    page: int | None = None,
    pageSize: int | None = None,
):
    """List entity properties; active entity scope supplies entityId."""
    owner_id = resolve_entity_id(entityId)
    if owner_id is None:
        return failure("Entity context is required to list properties.")

    payload = list_query_payload(
        entityId=owner_id,
        name=name,
        englishName=englishName,
        standardType=standardType,
        propertyType=propertyType,
        page=page,
        pageSize=pageSize,
    )
    return await call_upstream(tool_name=_LIST, payload=payload)


async def get_entity_property(
    guid: str,
    propertyType: PropertyType = _STANDARD,
):
    """Get one entity property. Read-only."""
    payload = {"guid": guid, "propertyType": propertyType}
    return await call_upstream(tool_name=_GET, payload=payload)


async def create_entity_property(
    name: str,
    englishName: str,
    parentEntityId: str | None = None,
    standardType: StandardType = "STRING",
    required: bool | None = None,
    description: str | None = None,
):
    """Create a standard property from minimal business input.

    Active entity scope supplies parentEntityId. The agent derives englishName
    and standardType; the backend derives acronym and remaining defaults.
    Set required=True for a required field. Requiredness belongs to the
    property itself and must not be represented by a NOT_NULL limitation.
    """
    owner_id = resolve_entity_id(parentEntityId)
    if owner_id is None:
        return failure("Entity context is required to create a property.")

    payload = omit_none(
        parentEntityId=owner_id,
        name=name,
        englishName=englishName,
        propertyType=_STANDARD,
        standardType=standardType,
        nullablity=required_nullability(required),
        description=description,
    )
    return await call_upstream(tool_name=_CREATE, payload=payload)


async def update_entity_property(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    standardType: StandardType | None = None,
    required: bool | None = None,
    description: str | None = None,
):
    """Update a standard property while preserving omitted values.

    Set required=True to make the property non-nullable and required=False to
    make it nullable. Do not create a NOT_NULL limitation for this purpose.
    """
    changes = (name, englishName, standardType, required, description)
    if all(value is None for value in changes):
        return failure("At least one entity-property field must be changed.")

    get_payload = {"guid": guid, "propertyType": _STANDARD}
    response = await call_upstream(tool_name=_GET, payload=get_payload)
    current, error = item_or_error(response, resource_name="entity property")
    if error:
        return error
    assert current is not None

    current_nullability = current.get("nullablity")
    requested_nullability = required_nullability(required)
    payload = omit_none(
        guid=guid,
        name=keep(current, "name", name),
        englishName=keep(current, "englishName", englishName),
        propertyType=_STANDARD,
        standardType=keep(current, "standardType", standardType),
        tableName=current.get("tableName"),
        collationType=current.get("collationType"),
        description=keep(current, "description", description),
        iconName=current.get("iconName"),
        nullablity=(
            current_nullability if required is None else requested_nullability
        ),
        acronym=current.get("acronym"),
    )
    if not payload.get("name") or not payload.get("englishName"):
        return failure("Current entity property is missing name or englishName.")
    if not payload.get("standardType"):
        return failure("Current standard property is missing standardType.")
    return await call_upstream(tool_name=_UPDATE, payload=payload)


async def delete_entity_property(guid: str):
    """Delete one standard property without cascading dependencies."""
    payload = {
        "guid": guid,
        "propertyType": _STANDARD,
        "deleteWithDependency": False,
    }
    return await call_upstream(tool_name=_DELETE, payload=payload)


TOOLS = (
    list_entity_properties,
    get_entity_property,
    create_entity_property,
    update_entity_property,
    delete_entity_property,
)
