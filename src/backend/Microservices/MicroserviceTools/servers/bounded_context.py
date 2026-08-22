"""Bounded context MCP — bounded context entity lifecycle.

Mount: /bounded-context/mcp
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

import settings
from core.create_envelope import create_guid_from_upstream_data, with_created_resource
from core.payloads import omit_none
from core.upstream import call_upstream as _call_upstream

mcp = FastMCP(
    settings.BOUNDED_CONTEXT_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

_LIST_TOOL = "boundedContext_list"
_DROPDOWN_LIST_TOOL = "boundedContext_dropdownlist"
_GET_TOOL = "boundedContext_get"
_CREATE_TOOL = "boundedContext_create"
_UPDATE_TOOL = "boundedContext_update"
_DELETE_TOOL = "boundedContext_delete"


def _get_item(response: dict) -> dict | None:
    """Extract a bounded-context item from the normalized upstream envelope."""
    upstream = response.get("data")
    if not isinstance(upstream, dict):
        return None
    item = upstream.get("data")
    return item if isinstance(item, dict) else None


@mcp.tool()
async def list_bounded_contexts(
    microserviceId: str | None = None,
):
    """
    List bounded contexts inside a microservice.

    No user input is required when the active request is already scoped to a
    microservice. microserviceId is an internal context fallback; do not ask
    the user for it.

    Read-only. No mutation.
    """
    if microserviceId is not None:
        return await _call_upstream(
            tool_name=_DROPDOWN_LIST_TOOL,
            payload={"microserviceId": microserviceId},
        )
    return await _call_upstream(tool_name=_LIST_TOOL, payload={})


@mcp.tool()
async def get_bounded_context(guid: str):
    """Get a bounded context by GUID. Read-only."""
    return await _call_upstream(tool_name=_GET_TOOL, payload={"guid": guid})


@mcp.tool()
async def create_bounded_context(
    name: str,
    englishName: str,
    microserviceId: str | None = None,
    acronym: str | None = None,
    description: str | None = None,
):
    """
    Create a bounded context under a microservice.

    The user only needs to provide the business name. The agent must derive a
    concise ASCII PascalCase englishName and may derive acronym. microserviceId
    comes from request context; pass it only as an internal fallback and never
    ask the user for a GUID. description is optional.

    Returns new bounded-context guid in data.data.
    """
    payload = omit_none(
        name=name,
        englishName=englishName,
        microserviceId=microserviceId,
        acronym=acronym,
        description=description,
    )
    result = await _call_upstream(tool_name=_CREATE_TOOL, payload=payload)
    guid = create_guid_from_upstream_data(result)
    if guid:
        return with_created_resource(result, "bounded_context", guid)
    return result


@mcp.tool()
async def update_bounded_context(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    acronym: str | None = None,
    description: str | None = None,
):
    """
    Update only the requested fields while preserving all omitted values.

    The upstream operation is not PATCH-safe, so this adapter reads the current
    item and sends a merged full update. The user never needs to repeat fields
    that are not changing.
    """
    if all(value is None for value in (name, englishName, acronym, description)):
        return {
            "success": False,
            "error": "At least one bounded-context field must be changed.",
        }

    current_response = await _call_upstream(
        tool_name=_GET_TOOL,
        payload={"guid": guid},
    )
    if not current_response.get("success"):
        return current_response

    current = _get_item(current_response)
    if current is None:
        return {
            "success": False,
            "error": "Upstream did not return the current bounded context.",
            "data": current_response.get("data"),
        }

    payload = dict(
        guid=guid,
        name=name if name is not None else current.get("name"),
        englishName=(
            englishName if englishName is not None else current.get("englishName")
        ),
        acronym=acronym if acronym is not None else current.get("acronym"),
        description=(
            description if description is not None else current.get("description")
        ),
    )
    if not payload["name"] or not payload["englishName"]:
        return {
            "success": False,
            "error": "Current bounded context is missing name or englishName.",
            "data": current_response.get("data"),
        }

    return await _call_upstream(tool_name=_UPDATE_TOOL, payload=payload)


@mcp.tool()
async def delete_bounded_context(guid: str):
    """Delete a bounded context by GUID; dependencies are never cascade-deleted."""
    return await _call_upstream(tool_name=_DELETE_TOOL, payload={"guid": guid})


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
