"""Microservice MCP - EntityDesigner microservice services.

Mount: /microservice/mcp
"""
from __future__ import annotations

from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

import settings
from core.create_envelope import create_guid_from_upstream_data, with_created_resource
from core.payloads import list_query_payload, omit_none
from core.upstream import call_upstream as _call_upstream

mcp = FastMCP(
    settings.MICROSERVICE_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

MultiLanguage = Literal["SINGLE", "MULTI"]
NamingConvention = Literal[
    "PASCAL_CASE", "CAMEL_CASE", "SNAKE_CASE", "UPPER_CASE", "LOWER_CASE"
]
GuidType = Literal["BYTE", "STRING"]
EnumType = Literal["BYTE", "INTEGER"]
DatabaseKind = Literal[
    "SQL_SERVER",
    "POSTGRE_SQL",
    "MY_SQL",
    "SQLITE",
    "ORACLE",
    "MONGO_DB",
    "ELASTIC",
    "ALL",
]
MicroserviceType = Literal["NO_CODE", "HIGH_CODE"]
AllowUnderscore = Literal["DISALLOW", "ALLOW"]

_ENUM_ALIASES: dict[str, str] = {
    "Single": "SINGLE",
    "Multi": "MULTI",
    "PascalCase": "PASCAL_CASE",
    "CamelCase": "CAMEL_CASE",
    "SnakeCase": "SNAKE_CASE",
    "UpperCase": "UPPER_CASE",
    "LowerCase": "LOWER_CASE",
    "Byte": "BYTE",
    "String": "STRING",
    "Integer": "INTEGER",
    "SqlServer": "SQL_SERVER",
    "PostgreSQL": "POSTGRE_SQL",
    "PostgreSql": "POSTGRE_SQL",
    "MySQL": "MY_SQL",
    "MySql": "MY_SQL",
    "Sqlite": "SQLITE",
    "Oracle": "ORACLE",
    "MongoDB": "MONGO_DB",
    "MongoDb": "MONGO_DB",
    "Elastic": "ELASTIC",
    "All": "ALL",
    "NoCode": "NO_CODE",
    "HighCode": "HIGH_CODE",
    "dev-env-template-1": "NO_CODE",
    "dev-env-template-2": "HIGH_CODE",
    "Disallow": "DISALLOW",
    "Allow": "ALLOW",
}


def _enum(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    trimmed = value.strip()
    return _ENUM_ALIASES.get(trimmed, trimmed)


def _microservice_payload(**fields: Any) -> dict[str, Any]:
    return omit_none(
        **{
            key: _enum(value)
            for key, value in fields.items()
        }
    )


@mcp.tool()
async def microservice_list(
    projectGuid: str | None = None,
    name: str | None = None,
    englishName: str | None = None,
    apiGuid: str | None = None,
    entityGuid: str | None = None,
    applicationServiceGuid: str | None = None,
    workflowGuid: str | None = None,
    isArchived: Literal["ARCHIVE", "UN_ARCHIVE", "DELETE"] | None = None,
    page: int | None = None,
    pageSize: int | None = None,
):
    """
    Official upstream microservice list service.

    Use first to discover microservice GUIDs. Filter by projectGuid when known.

    Read-only. No mutation.
    """
    payload = list_query_payload(
        projectGuid=projectGuid,
        name=name,
        englishName=englishName,
        apiGuid=apiGuid,
        entityGuid=entityGuid,
        applicationServiceGuid=applicationServiceGuid,
        workflowGuid=workflowGuid,
        isArchived=isArchived,
        page=page,
        pageSize=pageSize,
    )
    return await _call_upstream(tool_name="microservice_list", payload=payload)


@mcp.tool()
async def microservice_get(guid: str):
    """
    Official upstream microservice get service.

    Parameters:
      - guid (required): microservice UUID.

    Read-only. No mutation.
    """
    return await _call_upstream(tool_name="microservice_get", payload={"guid": guid})


@mcp.tool()
async def microservice_prefix_get(noInput: str | None = None):
    """
    Get the current user's microservice table prefix from upstream.

    Read-only. No mutation.
    """
    payload = omit_none(noInput=noInput)
    return await _call_upstream(tool_name="microservice_prefix_get", payload=payload)


@mcp.tool()
async def microservice_exportDocumentation(microserviceGuid: str):
    """
    Export generated documentation for a microservice.

    Parameters:
      - microserviceGuid (required): microservice UUID.

    Read-only. No mutation.
    """
    return await _call_upstream(
        tool_name="microservice_exportDocumentation",
        payload={"microserviceGuid": microserviceGuid},
    )


@mcp.tool()
async def microservice_create(
    name: str,
    englishName: str,
    projectGuid: str | None = None,
    description: str | None = None,
    microserviceType: MicroserviceType | None = "NO_CODE",
    databaseKind: DatabaseKind | None = None,
    namingConvention: NamingConvention | None = "PASCAL_CASE",
    multiLanguage: MultiLanguage | None = "SINGLE",
    defaultLanguage: str | None = None,
    enumType: EnumType | None = "BYTE",
    guidType: GuidType | None = "BYTE",
    tablePrefix: str | None = None,
    allowUnderscore: AllowUnderscore | None = None,
    iconName: str | None = None,
    physicalPath: str | None = None,
    webPath: str | None = None,
    templateGuid: str | None = None,
):
    """
    Official upstream microservice create service.

    Parameters:
      - name (required): display label.
      - englishName (required): programmatic key; no '_' or '.'.
      - projectGuid (optional): parent project UUID.
      - description (optional): human-readable description.
      - microserviceType (optional): NO_CODE or HIGH_CODE.
      - databaseKind (optional): SQL_SERVER, POSTGRE_SQL, MY_SQL, ...
      - namingConvention (optional): PASCAL_CASE, CAMEL_CASE, ...

    Returns new microservice guid in data.data.
    """
    payload = _microservice_payload(
        name=name,
        englishName=englishName,
        projectGuid=projectGuid,
        description=description,
        microserviceType=microserviceType,
        databaseKind=databaseKind,
        namingConvention=namingConvention,
        multiLanguage=multiLanguage,
        defaultLanguage=defaultLanguage,
        enumType=enumType,
        guidType=guidType,
        tablePrefix=tablePrefix,
        allowUnderscore=allowUnderscore,
        iconName=iconName,
        physicalPath=physicalPath,
        webPath=webPath,
        templateGuid=templateGuid,
    )
    result = await _call_upstream(tool_name="microservice_create", payload=payload)
    # microservice_create returns new guid in data.data
    guid = create_guid_from_upstream_data(result)
    if guid:
        return with_created_resource(result, "microservice", guid)
    return result


@mcp.tool()
async def microservice_update(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    description: str | None = None,
    databaseKind: DatabaseKind | None = None,
    microserviceType: MicroserviceType | None = None,
    namingConvention: NamingConvention | None = None,
    multiLanguage: MultiLanguage | None = None,
    defaultLanguage: str | None = None,
    enumType: EnumType | None = None,
    guidType: GuidType | None = None,
    tablePrefix: str | None = None,
    allowUnderscore: AllowUnderscore | None = None,
    iconName: str | None = None,
    physicalPath: str | None = None,
    webPath: str | None = None,
    updateAllEntities: bool | None = None,
):
    """
    Official upstream microservice update service.

    Only send fields to change. guid is required.
    """
    payload = _microservice_payload(
        guid=guid,
        name=name,
        englishName=englishName,
        description=description,
        databaseKind=databaseKind,
        microserviceType=microserviceType,
        namingConvention=namingConvention,
        multiLanguage=multiLanguage,
        defaultLanguage=defaultLanguage,
        enumType=enumType,
        guidType=guidType,
        tablePrefix=tablePrefix,
        allowUnderscore=allowUnderscore,
        iconName=iconName,
        physicalPath=physicalPath,
        webPath=webPath,
        updateAllEntities=updateAllEntities,
    )
    return await _call_upstream(tool_name="microservice_update", payload=payload)


@mcp.tool()
async def microservice_delete(guid: str):
    """Official upstream microservice delete service."""
    return await _call_upstream(tool_name="microservice_delete", payload={"guid": guid})


@mcp.tool()
async def list_microservices(
    projectGuid: str | None = None,
    name: str | None = None,
    englishName: str | None = None,
    page: int | None = None,
    pageSize: int | None = None,
):
    """Backward-compatible alias for microservice_list."""
    return await microservice_list(
        projectGuid=projectGuid,
        name=name,
        englishName=englishName,
        page=page,
        pageSize=pageSize,
    )


@mcp.tool()
async def get_microservice(guid: str):
    """Backward-compatible alias for microservice_get."""
    return await microservice_get(guid=guid)


@mcp.tool()
async def create_microservice(
    name: str,
    englishName: str,
    projectGuid: str | None = None,
    description: str | None = None,
    microserviceType: MicroserviceType | None = "NO_CODE",
    databaseKind: DatabaseKind | None = None,
    namingConvention: NamingConvention | None = "PASCAL_CASE",
):
    """Backward-compatible alias for microservice_create."""
    return await microservice_create(
        name=name,
        englishName=englishName,
        projectGuid=projectGuid,
        description=description,
        microserviceType=microserviceType,
        databaseKind=databaseKind,
        namingConvention=namingConvention,
    )


@mcp.tool()
async def update_microservice(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    description: str | None = None,
    databaseKind: DatabaseKind | None = None,
    microserviceType: MicroserviceType | None = None,
    namingConvention: NamingConvention | None = None,
):
    """Backward-compatible alias for microservice_update."""
    return await microservice_update(
        guid=guid,
        name=name,
        englishName=englishName,
        description=description,
        databaseKind=databaseKind,
        microserviceType=microserviceType,
        namingConvention=namingConvention,
    )


@mcp.tool()
async def delete_microservice(guid: str):
    """Backward-compatible alias for microservice_delete."""
    return await microservice_delete(guid=guid)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
