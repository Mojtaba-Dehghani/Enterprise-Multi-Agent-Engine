"""Custom Enum lifecycle and read-only SystemEnum catalog."""
from __future__ import annotations

from typing import Any

from core.payloads import list_query_payload, omit_none
from core.upstream import call_upstream
from features.application_service.contracts import EnumItemInput, EnumType
from features.application_service.support import (
    failure,
    require_id,
    upstream_item,
    upstream_items,
)

_LIST = "enum_list"
_GET = "enum_get"
_CREATE = "enum_create"
_UPDATE = "enum_update"
_DELETE = "enum_delete"
_ITEM_LIST = "enumItem_list"
_SYSTEM_LIST = "systemEnum_list"
_SYSTEM_GET = "systemEnum_get"
_SYSTEM_ITEM_LIST = "systemEnumItem_list"
_SYSTEM_ITEM_GET = "systemEnumItem_get"


def _normalize_items(items: list[EnumItemInput]) -> tuple[list[dict[str, Any]] | None, str | None]:
    if not items:
        return None, "At least one enum item is required."
    normalized: list[dict[str, Any]] = []
    for source in items:
        item = dict(source)
        showing_name = item.get("showingName") or item.get("name")
        system_name = item.get("systemName") or item.get("englishName")
        if not showing_name or not system_name:
            return None, "Every enum item requires showingName and systemName."
        normalized_item = {
            "showingName": showing_name,
            "systemName": system_name,
            "value": item.get("value"),
        }
        item_id = item.get("guid") or item.get("id")
        if item_id:
            normalized_item["guid"] = item_id
        normalized.append(normalized_item)
    supplied = [item.get("value") is not None for item in normalized]
    if any(supplied) and not all(supplied):
        return None, "Enum item values must either all be supplied or all be omitted."
    if not any(supplied):
        for value, item in enumerate(normalized):
            item["value"] = value
    return normalized, None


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


async def _load_all_enum_items(
    enum_id: str,
) -> tuple[list[dict[str, Any]] | None, dict[str, Any] | None]:
    items: list[dict[str, Any]] = []
    page = 1
    while True:
        response = await call_upstream(
            tool_name=_ITEM_LIST,
            payload=list_query_payload(enumId=enum_id, page=page, pageSize=200),
        )
        if not response.get("success"):
            return None, response
        for item in upstream_items(response):
            item["showingName"] = item.get("showingName") or item.get("name")
            item["systemName"] = item.get("systemName") or item.get("englishName")
            items.append(item)
        if not _has_next_page(response):
            return items, None
        page += 1


async def list_enums(
    microServiceId: str | None = None,
    name: str | None = None,
    englishName: str | None = None,
    enumType: EnumType | None = None,
    page: int | None = None,
    pageSize: int | None = None,
):
    """List custom enums in an explicit microservice scope."""
    resolved, error = require_id(microServiceId, "MICROSERVICE", "microServiceId")
    if error:
        return error
    return await call_upstream(
        tool_name=_LIST,
        payload=list_query_payload(
            microserviceId=resolved,
            name=name,
            englishName=englishName,
            enumType=enumType,
            page=page,
            pageSize=pageSize,
        ),
    )


async def get_enum(guid: str):
    """Get one custom enum together with its complete item collection."""
    response = await call_upstream(tool_name=_GET, payload={"guid": guid})
    current, error = upstream_item(response, "enum")
    if error:
        return error
    items, items_error = await _load_all_enum_items(guid)
    if items_error:
        return items_error
    return {"success": True, "data": {"enum": current, "items": items}}


async def list_enum_items(
    enumId: str,
    page: int | None = None,
    pageSize: int | None = None,
):
    """List items of one custom enum."""
    return await call_upstream(
        tool_name=_ITEM_LIST,
        payload=list_query_payload(enumId=enumId, page=page, pageSize=pageSize),
    )


async def create_enum(
    name: str,
    englishName: str,
    items: list[EnumItemInput],
    microServiceId: str | None = None,
    enumType: EnumType = "DEFAULT",
    description: str | None = None,
):
    """Create a custom enum; omitted item values become 0..n-1."""
    resolved, scope_error = require_id(microServiceId, "MICROSERVICE", "microServiceId")
    if scope_error:
        return scope_error
    normalized, validation_error = _normalize_items(items)
    if validation_error:
        return failure(validation_error)
    return await call_upstream(
        tool_name=_CREATE,
        payload=omit_none(
            name=name,
            englishName=englishName,
            description=description,
            enumType=enumType,
            itemsList=normalized,
            microServiceId=resolved,
        ),
    )


async def _replace_enum_items(
    guid: str,
    transform,
    **changes: Any,
):
    current_response = await call_upstream(tool_name=_GET, payload={"guid": guid})
    current, error = upstream_item(current_response, "enum")
    if error:
        return error
    assert current is not None
    current_items, items_error = await _load_all_enum_items(guid)
    if items_error:
        return items_error
    assert current_items is not None
    items = transform(current_items)
    if isinstance(items, dict) and items.get("success") is False:
        return items
    normalized, validation_error = _normalize_items(items)
    if validation_error:
        return failure(validation_error)
    payload = omit_none(
        guid=guid,
        name=changes.get("name") if changes.get("name") is not None else current.get("name"),
        englishName=(
            changes.get("englishName")
            if changes.get("englishName") is not None
            else current.get("englishName")
        ),
        description=(
            changes.get("description")
            if changes.get("description") is not None
            else current.get("description")
        ),
        itemsList=normalized,
    )
    return await call_upstream(tool_name=_UPDATE, payload=payload)


async def update_enum(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    description: str | None = None,
):
    """Update enum metadata without changing its items."""
    if all(value is None for value in (name, englishName, description)):
        return failure("At least one enum field must be changed.")
    return await _replace_enum_items(
        guid,
        lambda items: items,
        name=name,
        englishName=englishName,
        description=description,
    )


async def add_enum_item(
    enumId: str,
    showingName: str,
    systemName: str,
    value: int | None = None,
):
    """Add an item through enum_get + full enum_update."""
    def add(items: list[dict[str, Any]]):
        if any(item.get("systemName") == systemName for item in items):
            return failure("An enum item with this systemName already exists.")
        next_value = value
        if next_value is None:
            used = [item.get("value") for item in items if isinstance(item.get("value"), int)]
            next_value = max(used, default=-1) + 1
        return [*items, {"showingName": showingName, "systemName": systemName, "value": next_value}]

    return await _replace_enum_items(enumId, add)


async def update_enum_item(
    enumId: str,
    itemId: str,
    showingName: str | None = None,
    systemName: str | None = None,
    value: int | None = None,
):
    """Update an item through enum_get + full enum_update."""
    if all(candidate is None for candidate in (showingName, systemName, value)):
        return failure("At least one enum item field must be changed.")

    def update(items: list[dict[str, Any]]):
        found = False
        for item in items:
            if str(item.get("guid") or item.get("id")) != itemId:
                continue
            found = True
            if showingName is not None:
                item["showingName"] = showingName
            if systemName is not None:
                item["systemName"] = systemName
            if value is not None:
                item["value"] = value
        return items if found else failure("Enum item was not found.")

    return await _replace_enum_items(enumId, update)


async def delete_enum_item(enumId: str, itemId: str):
    """Delete an item through enum_get + full enum_update."""
    def remove(items: list[dict[str, Any]]):
        remaining = [item for item in items if str(item.get("guid") or item.get("id")) != itemId]
        if len(remaining) == len(items):
            return failure("Enum item was not found.")
        if not remaining:
            return failure("An enum must retain at least one item.")
        return remaining

    return await _replace_enum_items(enumId, remove)


async def delete_enum(guid: str):
    """Delete a custom enum."""
    return await call_upstream(tool_name=_DELETE, payload={"guid": guid})


async def list_system_enums(
    name: str | None = None,
    englishName: str | None = None,
    page: int | None = None,
    pageSize: int | None = None,
):
    """List platform-managed SystemEnums."""
    return await call_upstream(
        tool_name=_SYSTEM_LIST,
        payload=list_query_payload(
            name=name,
            englishName=englishName,
            page=page,
            pageSize=pageSize,
        ),
    )


async def get_system_enum(guid: str):
    """Get one platform-managed SystemEnum."""
    return await call_upstream(tool_name=_SYSTEM_GET, payload={"guid": guid})


async def list_system_enum_items(
    systemEnumId: str,
    page: int | None = None,
    pageSize: int | None = None,
):
    """List items of a platform-managed SystemEnum."""
    return await call_upstream(
        tool_name=_SYSTEM_ITEM_LIST,
        payload=list_query_payload(
            systemEnumId=systemEnumId,
            page=page,
            pageSize=pageSize,
        ),
    )


async def get_system_enum_item(guid: str):
    """Get one platform-managed SystemEnum item."""
    return await call_upstream(tool_name=_SYSTEM_ITEM_GET, payload={"guid": guid})


READ_TOOLS = (
    list_enums,
    get_enum,
    list_enum_items,
    list_system_enums,
    get_system_enum,
    list_system_enum_items,
    get_system_enum_item,
)
WRITE_TOOLS = (
    create_enum,
    update_enum,
    add_enum_item,
    update_enum_item,
    delete_enum_item,
    delete_enum,
)
