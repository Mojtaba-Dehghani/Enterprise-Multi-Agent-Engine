"""Product MCP — KCS product entity lifecycle.

Mount: /product/mcp

Manages KCS products: list, read, create, update, and delete.
Each tool is a thin wrapper over the upstream KCS MCP.
"""
from __future__ import annotations

from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

import settings
from core.create_envelope import create_guid_from_upstream_data, with_created_resource
from core.upstream import call_upstream as _call_upstream

mcp = FastMCP(
    settings.PRODUCT_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

ExportType = Literal["Word", "Pdf", "Excel", "BPMN", "CMMN"]
ListDataType = Literal["RowData", "BottomRowData", "All"]
SortDirection = Literal["Asc", "Desc"]
AdvancedFilterOperator = Literal["AND", "OR"]
FilterOperator = Literal[
    "EQUALS",
    "NOTEQUAL",
    "CONTAINS",
    "NOTCONTAINS",
    "GREATERTHAN",
    "GREATERTHANOREQUAL",
    "LESSTHAN",
    "LESSTHANOREQUAL",
    "IN",
    "NOTIN",
    "INRANGE",
    "ISNULL",
    "ISNOTNULL",
    "ISEMPTY",
    "ISNOTEMPTY",
]


@mcp.tool()
async def get_product_list(
    projectGuid: str,
    name: str | None = None,
    englishName: str | None = None,
    page: int | None = None,
    pageSize: int | None = None,
    sort: str | None = None,
    sortDir: str | None = None,
    sorts: list[dict[str, Any]] | None = None,
    filter: dict[str, Any] | None = None,
    dynamicFilter: list[dict[str, Any]] | None = None,
    exportType: ExportType | None = None,
    listDataType: ListDataType | None = None,
    exportColumns: list[str] | None = None,
    advancedFilter: dict[str, Any] | None = None,
):
    """
    List products in a KCS project.

    Use this first to discover product GUIDs before reading, editing, or deleting.

    Parameters:
      - projectGuid (required): project UUID.
      - name / englishName (optional): filter by display or programmatic name.
      - page / pageSize (optional): pagination.
      - sort / sortDir / sorts (optional): sorting.
      - filter / dynamicFilter / advancedFilter (optional): structured filters.
      - exportType / listDataType / exportColumns (optional): export options.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}

    Read-only. No mutation.
    """
    payload: dict[str, Any] = {"projectGuid": projectGuid}
    if name is not None:
        payload["name"] = name
    if englishName is not None:
        payload["englishName"] = englishName
    if page is not None:
        payload["page"] = page
    if pageSize is not None:
        payload["pageSize"] = pageSize
    if sort is not None:
        payload["sort"] = sort
    if sortDir is not None:
        payload["sortDir"] = sortDir
    if sorts is not None:
        payload["sorts"] = sorts
    if filter is not None:
        payload["filter"] = filter
    if dynamicFilter is not None:
        payload["dynamicFilter"] = dynamicFilter
    if exportType is not None:
        payload["exportType"] = exportType
    if listDataType is not None:
        payload["listDataType"] = listDataType
    if exportColumns is not None:
        payload["exportColumns"] = exportColumns
    if advancedFilter is not None:
        payload["advancedFilter"] = advancedFilter
    return await _call_upstream(tool_name="get_product_list", payload=payload)


@mcp.tool()
async def get_product(guid: str):
    """
    Get a single product by its GUID.

    Parameters:
      - guid (required): product UUID.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}

    Read-only. No mutation.
    """
    return await _call_upstream(tool_name="get_product", payload={"guid": guid})


@mcp.tool()
async def create_product(
    name: str,
    englishName: str,
    projectGuid: str,
    acronym: str,
    description: str,
):
    """
    Create a new product in a KCS project.

    Parameters:
      - name (required): display name.
      - englishName (required): programmatic key.
      - projectGuid (required): parent project UUID.
      - acronym (required): short identifier.
      - description (required): product description.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}
    """
    payload = {
        "name": name,
        "englishName": englishName,
        "projectGuid": projectGuid,
        "acronym": acronym,
        "description": description,
    }
    result = await _call_upstream(tool_name="create_product", payload=payload)
    guid = create_guid_from_upstream_data(result)
    if guid:
        return with_created_resource(result, "product", guid)
    return result


@mcp.tool()
async def update_product(
    guid: str,
    name: str,
    description: str,
):
    """
    Update an existing product.

    Parameters:
      - guid (required): product UUID to update.
      - name (required): new display name.
      - description (required): new description.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}
    """
    payload = {
        "guid": guid,
        "name": name,
        "description": description,
    }
    return await _call_upstream(tool_name="update_product", payload=payload)


@mcp.tool()
async def delete_product(guid: str):
    """
    Delete a product by its GUID.

    Confirm the GUID with get_product_list / get_product first; deletion is
    irreversible.

    Parameters:
      - guid (required): product UUID to delete.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}
    """
    return await _call_upstream(tool_name="delete_product", payload={"guid": guid})


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
