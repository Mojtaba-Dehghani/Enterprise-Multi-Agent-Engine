"""Case type MCP — WorkDesigner case/file (پرونده) lifecycle.

Mount: /case-type/mcp
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

import settings
from core.create_envelope import create_guid_from_upstream_data, with_created_resource
from core.payloads import omit_none
from core.upstream import call_upstream as _call_upstream

mcp = FastMCP(
    settings.CASE_TYPE_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)


@mcp.tool()
async def create_case_type(
    persianName: str,
    englishName: str,
    mainEntityId: str | None = None,
    description: str | None = None,
    acronym: str | None = None,
    caseTypeGuid: str | None = None,
    color: str | None = None,
):
    """
    Create a case type / file type (پرونده) under a bounded context.

    Wraps upstream create_case_type. englishName should be PascalCase.
    mainEntityId is the related entity GUID when the case is entity-backed.

    Returns new case-type guid in data.data.
    """
    payload = omit_none(
        persianName=persianName,
        englishName=englishName,
        mainEntityId=mainEntityId,
        description=description,
        acronym=acronym,
        caseTypeGuid=caseTypeGuid,
        color=color,
    )
    result = await _call_upstream(tool_name="create_case_type", payload=payload)
    guid = create_guid_from_upstream_data(result)
    if guid:
        return with_created_resource(result, "case_type", guid)
    return result


@mcp.tool()
async def import_case_type_cmmn(
    caseTypeId: str,
    xml: str | None = None,
    version: str | None = None,
    addToCurrent: bool | None = None,
    logDescription: str | None = None,
):
    """
    Import CMMN XML into an existing case type.

    Wraps upstream import_plain_cmmn.
    """
    payload = omit_none(
        caseTypeId=caseTypeId,
        xml=xml,
        version=version,
        addToCurrent=addToCurrent,
        logDescription=logDescription,
    )
    return await _call_upstream(tool_name="import_plain_cmmn", payload=payload)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
