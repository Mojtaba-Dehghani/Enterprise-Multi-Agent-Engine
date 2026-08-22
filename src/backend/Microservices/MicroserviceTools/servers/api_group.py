"""API Group MCP — grouping for general ApplicationServices.

Mount: /api-group/mcp
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

import settings
from core.create_envelope import create_guid_from_upstream_data, with_created_resource
from core.payloads import list_query_payload, omit_none
from core.upstream import call_upstream as _call_upstream

mcp = FastMCP(
    settings.API_GROUP_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)


@mcp.tool()
async def list_api_groups(
    boundedContextId: str | None = None,
    name: str | None = None,
    englishName: str | None = None,
    isRemote: bool | None = None,
    page: int | None = None,
    pageSize: int | None = None,
):
    """
    List API groups inside a bounded context.

    Read-only. No mutation.
    """
    payload = list_query_payload(
        boundedContextId=boundedContextId,
        name=name,
        englishName=englishName,
        isRemote=isRemote,
        page=page,
        pageSize=pageSize,
    )
    return await _call_upstream(tool_name="get_api_group_list", payload=payload)


@mcp.tool()
async def get_api_group(guid: str):
    """Get an API group by GUID. Read-only."""
    return await _call_upstream(tool_name="get_api_group", payload={"guid": guid})


@mcp.tool()
async def create_api_group(
    boundedContextId: str,
    name: str,
    englishName: str,
    acronym: str | None = None,
    description: str | None = None,
    isRemote: bool | None = None,
):
    """
    Create an API group under a bounded context.

    boundedContextId is required. Returns new api-group guid in data.data.
    """
    payload = omit_none(
        boundedContextId=boundedContextId,
        name=name,
        englishName=englishName,
        acronym=acronym,
        description=description,
        isRemote=isRemote,
    )
    result = await _call_upstream(tool_name="create_api_group", payload=payload)
    guid = create_guid_from_upstream_data(result)
    if guid:
        return with_created_resource(result, "api_group", guid)
    return result


@mcp.tool()
async def update_api_group(
    guid: str,
    boundedContextId: str | None = None,
    name: str | None = None,
    englishName: str | None = None,
    acronym: str | None = None,
    description: str | None = None,
    isRemote: bool | None = None,
):
    """Update an API group (partial update)."""
    payload = omit_none(
        guid=guid,
        boundedContextId=boundedContextId,
        name=name,
        englishName=englishName,
        acronym=acronym,
        description=description,
        isRemote=isRemote,
    )
    return await _call_upstream(tool_name="update_api_group", payload=payload)


@mcp.tool()
async def delete_api_group(guid: str):
    """Delete an API group by GUID."""
    return await _call_upstream(tool_name="delete_api_group", payload={"guid": guid})


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
