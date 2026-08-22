"""Entity-property limitation lifecycle tools."""
from __future__ import annotations

from core.payloads import list_query_payload, omit_none
from core.upstream import call_upstream
from features.entity.contracts import LimitationType
from features.entity.limitation_rules import validate_availability, validate_operands
from features.entity.support import (
    failure,
    item_or_error,
    keep,
    resolve_property_id,
)

_LIST = "entityValueObjectPropertyLimitation_list"
_GET = "entityValueObjectPropertyLimitation_get"
_DROPDOWN = "entityValueObjectPropertyLimitation_dropdownlist"
_CREATE = "entityValueObjectPropertyLimitation_create"
_UPDATE = "entityValueObjectPropertyLimitation_update"
_DELETE = "entityValueObjectPropertyLimitation_delete"


async def list_entity_property_limitations(
    entityPropertyId: str | None = None,
    limitationType: LimitationType | None = None,
    page: int | None = None,
    pageSize: int | None = None,
):
    """List limitations on a standard entity property."""
    property_id = resolve_property_id(entityPropertyId)
    if property_id is None:
        return failure("Entity-property context is required to list limitations.")

    payload = list_query_payload(
        propertyStandardId=property_id,
        name=limitationType,
        page=page,
        pageSize=pageSize,
    )
    return await call_upstream(tool_name=_LIST, payload=payload)


async def list_available_entity_property_limitations(
    entityPropertyId: str | None = None,
):
    """List limitation types allowed for a property's standard type."""
    property_id = resolve_property_id(entityPropertyId)
    if property_id is None:
        return failure("Entity-property context is required to list limitations.")

    payload = {"propertyStandardId": property_id}
    return await call_upstream(tool_name=_DROPDOWN, payload=payload)


async def get_entity_property_limitation(guid: str):
    """Get one entity-property limitation. Read-only."""
    return await call_upstream(tool_name=_GET, payload={"guid": guid})


async def create_entity_property_limitation(
    limitationType: LimitationType,
    entityPropertyId: str | None = None,
    limitationOperandFirst: str | None = None,
    limitationOperandSecond: str | None = None,
    description: str | None = None,
    relatedEntityPropertyId: str | None = None,
):
    """Create a limitation using only its required semantic values.

    The limitation must be available for the target property's standard type
    and current state. For a required field, use required=True while creating
    or updating the property; NOT_NULL is not a general required-field flag.
    """
    property_id = resolve_property_id(entityPropertyId)
    if property_id is None:
        return failure("Entity-property context is required to create a limitation.")

    error = validate_operands(
        limitationType,
        limitationOperandFirst,
        limitationOperandSecond,
        relatedEntityPropertyId,
    )
    if error:
        return error

    availability_response = await list_available_entity_property_limitations(
        entityPropertyId=property_id,
    )
    error = validate_availability(limitationType, availability_response)
    if error:
        return error

    payload = omit_none(
        entityPropertyId=property_id,
        limitationType=limitationType,
        limitationOperandFirst=limitationOperandFirst,
        limitationOperandSecond=limitationOperandSecond,
        description=description,
        relatedEntityPropertyId=relatedEntityPropertyId,
    )
    return await call_upstream(tool_name=_CREATE, payload=payload)


async def update_entity_property_limitation(
    guid: str,
    entityPropertyId: str | None = None,
    limitationOperandFirst: str | None = None,
    limitationOperandSecond: str | None = None,
    description: str | None = None,
    relatedEntityPropertyId: str | None = None,
):
    """Update limitation values while preserving its immutable type."""
    changes = (
        limitationOperandFirst,
        limitationOperandSecond,
        description,
        relatedEntityPropertyId,
    )
    if all(value is None for value in changes):
        return failure("At least one limitation field must be changed.")

    property_id = resolve_property_id(entityPropertyId)
    if property_id is None:
        return failure("Entity-property context is required to update a limitation.")

    response = await call_upstream(tool_name=_GET, payload={"guid": guid})
    current, error = item_or_error(response, resource_name="limitation")
    if error:
        return error
    assert current is not None

    limitation_type = current.get("limitationType")
    if not isinstance(limitation_type, str):
        return failure("Current limitation is missing limitationType.")

    first = keep(current, "limitationOperandFirst", limitationOperandFirst)
    second = keep(current, "limitationOperandSecond", limitationOperandSecond)
    related_id = keep(current, "relatedEntityPropertyId", relatedEntityPropertyId)
    error = validate_operands(limitation_type, first, second, related_id)
    if error:
        return error

    payload = omit_none(
        guid=guid,
        entityPropertyId=property_id,
        limitationType=limitation_type,
        limitationOperandFirst=first,
        limitationOperandSecond=second,
        description=keep(current, "description", description),
        relatedEntityPropertyId=related_id,
    )
    return await call_upstream(tool_name=_UPDATE, payload=payload)


async def delete_entity_property_limitation(guid: str):
    """Delete exactly one limitation; bulk deletion stays disabled."""
    payload = {"guid": guid, "deleteWithStandardType": False}
    return await call_upstream(tool_name=_DELETE, payload=payload)


TOOLS = (
    list_entity_property_limitations,
    list_available_entity_property_limitations,
    get_entity_property_limitation,
    create_entity_property_limitation,
    update_entity_property_limitation,
    delete_entity_property_limitation,
)
