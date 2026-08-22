"""Workflow MCP — WorkDesigner process (فرایند) lifecycle.

Mount: /workflow/mcp
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

import settings
from core.create_envelope import create_guid_from_upstream_data, with_created_resource
from core.payloads import omit_none
from core.upstream import call_upstream as _call_upstream

mcp = FastMCP(
    settings.WORKFLOW_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)


@mcp.tool()
async def create_workflow(
    workFlowName: str,
    wfEngName: str,
    boundedContextId: str | None = None,
    microServiceId: str | None = None,
    acronym: str | None = None,
    description: str | None = None,
    version: str | None = None,
    nameVersion: str | None = None,
    workflowGuid: str | None = None,
    bpmnStructure: str | None = None,
):
    """
    Create a workflow/process (فرایند) under a bounded context.

    Wraps upstream create_app_wf. Prefer boundedContextId (and microServiceId
    when known). englishName maps to wfEngName (PascalCase letters).

    Returns new workflow guid in data.data.
    """
    payload = omit_none(
        workFlowName=workFlowName,
        wfEngName=wfEngName,
        boundedContextId=boundedContextId,
        microServiceId=microServiceId,
        acronym=acronym,
        description=description,
        version=version,
        nameVersion=nameVersion,
        workflowGuid=workflowGuid,
        bpmnStructure=bpmnStructure,
    )
    result = await _call_upstream(tool_name="create_app_wf", payload=payload)
    guid = create_guid_from_upstream_data(result)
    if guid:
        return with_created_resource(result, "workflow", guid)
    return result


@mcp.tool()
async def import_workflow_bpmn(
    workFlowGuid: str,
    xml: str | None = None,
    version: str | None = None,
    addToCurrent: bool | None = None,
    logDescription: str | None = None,
):
    """
    Import BPMN XML into an existing workflow.

    Wraps upstream import_plain_bpmn. Provide workFlowGuid and xml.
    """
    payload = omit_none(
        workFlowGuid=workFlowGuid,
        xml=xml,
        version=version,
        addToCurrent=addToCurrent,
        logDescription=logDescription,
    )
    return await _call_upstream(tool_name="import_plain_bpmn", payload=payload)


@mcp.tool()
async def import_new_workflow_bpmn(
    workFlowGuid: str,
    xml: str | None = None,
    version: str | None = None,
    logDescription: str | None = None,
):
    """
    Import a new BPMN diagram for a workflow version.

    Wraps upstream import_new_plain_bpmn.
    """
    payload = omit_none(
        workFlowGuid=workFlowGuid,
        xml=xml,
        version=version,
        logDescription=logDescription,
    )
    return await _call_upstream(tool_name="import_new_plain_bpmn", payload=payload)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
