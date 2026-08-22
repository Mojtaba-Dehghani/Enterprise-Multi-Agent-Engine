"""Project MCP — Workspace project entity lifecycle.

Mount: /project/mcp

Manages workspace projects: list, read, create, and update.
Each tool is a thin wrapper over the upstream Workspace MCP.
"""
from __future__ import annotations

from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

import settings
from core.create_envelope import create_guid_from_upstream_data, with_created_resource
from core.upstream import call_upstream as _call_upstream

mcp = FastMCP(
    settings.PROJECT_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

ExportType = Literal["Word", "Pdf", "Excel", "BPMN", "CMMN"]
ListDataType = Literal["RowData", "BottomRowData", "All"]


def _omit_none(**fields: Any) -> dict[str, Any]:
    return {key: value for key, value in fields.items() if value is not None}


def _list_query_payload(
    *,
    id: float | None = None,
    guid: str | None = None,
    farsiName: str | None = None,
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
) -> dict[str, Any]:
    return _omit_none(
        id=id,
        guid=guid,
        farsiName=farsiName,
        englishName=englishName,
        page=page,
        pageSize=pageSize,
        sort=sort,
        sortDir=sortDir,
        sorts=sorts,
        filter=filter,
        dynamicFilter=dynamicFilter,
        exportType=exportType,
        listDataType=listDataType,
        exportColumns=exportColumns,
        advancedFilter=advancedFilter,
    )


def _project_mutation_payload(
    *,
    farsiName: str | None = None,
    englishName: str | None = None,
    databaseKind: int | None = None,
    databaseServerAddress: str | None = None,
    dbName: str | None = None,
    dbuser: str | None = None,
    dbPassword: str | None = None,
    webServerAddress: str | None = None,
    virtualDirectoryName: str | None = None,
    webServerUserName: str | None = None,
    webServerPassword: str | None = None,
    webFileAddress: str | None = None,
    dbmsCollation: str | None = None,
    dataBaseFileAddress: str | None = None,
    dbAUserName: str | None = None,
    dbAPassword: str | None = None,
    sysUser: str | None = None,
    sysPass: str | None = None,
    projectKind: int | None = None,
    webServiceAddress: str | None = None,
    dotNetVersion: float | None = None,
    layerNumber: float | None = None,
    uiType: float | None = None,
    uiProperties: str | None = None,
    properties: str | None = None,
    guid: str | None = None,
    pictureType: str | None = None,
    enableLanguageSetting: int | None = None,
    description: str | None = None,
    iconName: str | None = None,
    acronym: str | None = None,
) -> dict[str, Any]:
    return _omit_none(
        farsiName=farsiName,
        englishName=englishName,
        databaseKind=databaseKind,
        databaseServerAddress=databaseServerAddress,
        dbName=dbName,
        dbuser=dbuser,
        dbPassword=dbPassword,
        webServerAddress=webServerAddress,
        virtualDirectoryName=virtualDirectoryName,
        webServerUserName=webServerUserName,
        webServerPassword=webServerPassword,
        webFileAddress=webFileAddress,
        dbmsCollation=dbmsCollation,
        dataBaseFileAddress=dataBaseFileAddress,
        dbAUserName=dbAUserName,
        dbAPassword=dbAPassword,
        sysUser=sysUser,
        sysPass=sysPass,
        projectKind=projectKind,
        webServiceAddress=webServiceAddress,
        dotNetVersion=dotNetVersion,
        layerNumber=layerNumber,
        uiType=uiType,
        uiProperties=uiProperties,
        properties=properties,
        guid=guid,
        pictureType=pictureType,
        enableLanguageSetting=enableLanguageSetting,
        description=description,
        iconName=iconName,
        acronym=acronym,
    )


@mcp.tool()
async def get_project_list(
    id: float | None = None,
    guid: str | None = None,
    farsiName: str | None = None,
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
    List workspace projects.

    Use this first to discover project GUIDs before reading or editing.

    Parameters (all optional):
      - id / guid: filter by numeric id or UUID.
      - farsiName / englishName: filter by display or programmatic name.
      - page / pageSize: pagination.
      - sort / sortDir / sorts: sorting.
      - filter / dynamicFilter / advancedFilter: structured filters.
      - exportType / listDataType / exportColumns: export options.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}

    Read-only. No mutation.
    """
    payload = _list_query_payload(
        id=id,
        guid=guid,
        farsiName=farsiName,
        englishName=englishName,
        page=page,
        pageSize=pageSize,
        sort=sort,
        sortDir=sortDir,
        sorts=sorts,
        filter=filter,
        dynamicFilter=dynamicFilter,
        exportType=exportType,
        listDataType=listDataType,
        exportColumns=exportColumns,
        advancedFilter=advancedFilter,
    )
    return await _call_upstream(tool_name="get_project_list", payload=payload)


@mcp.tool()
async def get_project(
    id: float | None = None,
    guid: str | None = None,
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
    Get a workspace project by id or GUID.

    Provide at least one of id or guid to identify the project.

    Parameters (all optional in schema; id or guid recommended):
      - id / guid: project identifier.
      - page / pageSize / sort / sortDir / sorts: query options.
      - filter / dynamicFilter / advancedFilter: structured filters.
      - exportType / listDataType / exportColumns: export options.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}

    Read-only. No mutation.
    """
    payload = _list_query_payload(
        id=id,
        guid=guid,
        page=page,
        pageSize=pageSize,
        sort=sort,
        sortDir=sortDir,
        sorts=sorts,
        filter=filter,
        dynamicFilter=dynamicFilter,
        exportType=exportType,
        listDataType=listDataType,
        exportColumns=exportColumns,
        advancedFilter=advancedFilter,
    )
    return await _call_upstream(tool_name="get_project", payload=payload)


@mcp.tool()
async def create_project(
    farsiName: str | None = None,
    englishName: str | None = None,
    databaseKind: int | None = None,
    databaseServerAddress: str | None = None,
    dbName: str | None = None,
    dbuser: str | None = None,
    dbPassword: str | None = None,
    webServerAddress: str | None = None,
    virtualDirectoryName: str | None = None,
    webServerUserName: str | None = None,
    webServerPassword: str | None = None,
    webFileAddress: str | None = None,
    dbmsCollation: str | None = None,
    dataBaseFileAddress: str | None = None,
    dbAUserName: str | None = None,
    dbAPassword: str | None = None,
    sysUser: str | None = None,
    sysPass: str | None = None,
    projectKind: int | None = None,
    webServiceAddress: str | None = None,
    dotNetVersion: float | None = None,
    layerNumber: float | None = None,
    uiType: float | None = None,
    uiProperties: str | None = None,
    properties: str | None = None,
    guid: str | None = None,
    pictureType: str | None = None,
    enableLanguageSetting: int | None = None,
    description: str | None = None,
    iconName: str | None = None,
    acronym: str | None = None,
):
    """
    Create a new workspace project.

    Send the fields required by your workspace configuration. All parameters
    are optional in the upstream schema; typically farsiName and englishName
    are needed.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}
    """
    payload = _project_mutation_payload(
        farsiName=farsiName,
        englishName=englishName,
        databaseKind=databaseKind,
        databaseServerAddress=databaseServerAddress,
        dbName=dbName,
        dbuser=dbuser,
        dbPassword=dbPassword,
        webServerAddress=webServerAddress,
        virtualDirectoryName=virtualDirectoryName,
        webServerUserName=webServerUserName,
        webServerPassword=webServerPassword,
        webFileAddress=webFileAddress,
        dbmsCollation=dbmsCollation,
        dataBaseFileAddress=dataBaseFileAddress,
        dbAUserName=dbAUserName,
        dbAPassword=dbAPassword,
        sysUser=sysUser,
        sysPass=sysPass,
        projectKind=projectKind,
        webServiceAddress=webServiceAddress,
        dotNetVersion=dotNetVersion,
        layerNumber=layerNumber,
        uiType=uiType,
        uiProperties=uiProperties,
        properties=properties,
        guid=guid,
        pictureType=pictureType,
        enableLanguageSetting=enableLanguageSetting,
        description=description,
        iconName=iconName,
        acronym=acronym,
    )
    result = await _call_upstream(tool_name="create_project", payload=payload)
    guid = create_guid_from_upstream_data(result)
    if guid:
        return with_created_resource(result, "project", guid)
    return result


@mcp.tool()
async def update_project(
    guid: str | None = None,
    farsiName: str | None = None,
    englishName: str | None = None,
    databaseKind: int | None = None,
    databaseServerAddress: str | None = None,
    dbName: str | None = None,
    dbuser: str | None = None,
    dbPassword: str | None = None,
    webServerAddress: str | None = None,
    virtualDirectoryName: str | None = None,
    webServerUserName: str | None = None,
    webServerPassword: str | None = None,
    webFileAddress: str | None = None,
    dbmsCollation: str | None = None,
    dataBaseFileAddress: str | None = None,
    dbAUserName: str | None = None,
    dbAPassword: str | None = None,
    sysUser: str | None = None,
    sysPass: str | None = None,
    projectKind: int | None = None,
    webServiceAddress: str | None = None,
    dotNetVersion: float | None = None,
    layerNumber: float | None = None,
    uiType: float | None = None,
    uiProperties: str | None = None,
    properties: str | None = None,
    pictureType: str | None = None,
    enableLanguageSetting: int | None = None,
    description: str | None = None,
    iconName: str | None = None,
):
    """
    Update an existing workspace project (partial update).

    Only send fields you want to change. Omitted fields keep their current
    server values. Provide guid to identify the project.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}
    """
    payload = _project_mutation_payload(
        guid=guid,
        farsiName=farsiName,
        englishName=englishName,
        databaseKind=databaseKind,
        databaseServerAddress=databaseServerAddress,
        dbName=dbName,
        dbuser=dbuser,
        dbPassword=dbPassword,
        webServerAddress=webServerAddress,
        virtualDirectoryName=virtualDirectoryName,
        webServerUserName=webServerUserName,
        webServerPassword=webServerPassword,
        webFileAddress=webFileAddress,
        dbmsCollation=dbmsCollation,
        dataBaseFileAddress=dataBaseFileAddress,
        dbAUserName=dbAUserName,
        dbAPassword=dbAPassword,
        sysUser=sysUser,
        sysPass=sysPass,
        projectKind=projectKind,
        webServiceAddress=webServiceAddress,
        dotNetVersion=dotNetVersion,
        layerNumber=layerNumber,
        uiType=uiType,
        uiProperties=uiProperties,
        properties=properties,
        pictureType=pictureType,
        enableLanguageSetting=enableLanguageSetting,
        description=description,
        iconName=iconName,
    )
    return await _call_upstream(tool_name="update_project", payload=payload)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
