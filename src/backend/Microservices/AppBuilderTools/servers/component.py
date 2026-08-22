"""Component MCP — metadata, states, and properties for one UI component.

Mount: /component/mcp
Element tree/style tools live on element-server (/element/mcp).
"""
from __future__ import annotations

import json
from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

import settings
from core.upstream import call_upstream as _call_upstream
from core.upstream import unwrap_upstream_data

mcp = FastMCP(
    settings.COMPONENT_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

StateType = Literal[
    "BOOLEAN", "ARRAY", "NUMBER", "STRING", "OBJECT", "FUNCTION", "GUID"
]

ParameterType = Literal[
    "BOOLEAN", "ARRAY", "NUMBER", "STRING", "OBJECT", "FUNCTION", "GUID"
]

JavaScriptParameterType = Literal["STRING", "NUMBER", "BOOLEAN", "ARRAY", "OBJECT"]


# =========================================================
# ------------------- Component Metadata ------------------
# =========================================================


ResourceType = Literal["PAGE", "LAYOUT", "NORMAL"]


@mcp.tool()
async def resolve_component(resourceType: ResourceType, resourceGuid: str):
    """
    Resolve a page, layout, or component guid to its component metadata record.

    Every page and layout has an auto-created backing component. For UI design
    use ``data.guid`` from this response (not the page/layout catalog guid).

    Parameters:
      - resourceType (required): ``PAGE``, ``LAYOUT``, or ``NORMAL``
        (what ``resourceGuid`` refers to).
      - resourceGuid (required): GUID of that page, layout, or component.

    Examples:
      resolve_component(resourceType="PAGE", resourceGuid="<page-guid>")
      resolve_component(resourceType="LAYOUT", resourceGuid="<layout-guid>")
      resolve_component(resourceType="NORMAL", resourceGuid="<component-guid>")

    Read-only. No mutation.
    """
    payload = {
        "resourceType": resourceType,
        "resourceGuid": resourceGuid,
    }
    return await _call_upstream(tool_name="componentOfApp_get", payload=payload)


@mcp.tool()
async def update_component(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    description: str | None = None,
):
    """
    Update an existing component (partial update).

    Only send fields you want to change.

    Parameters:
      - guid (required): Component GUID to update.
      - name (optional): Display label.
      - englishName (optional): Programmatic key.
      - description (optional): Description text.
    """
    payload = {
        "guid": guid,
        "name": name,
        "englishName": englishName,
        "description": description,
    }
    return await _call_upstream(tool_name="componentOfApp_update", payload=payload)


@mcp.tool()
async def list_component_problems(componentId: str):
    """
    List design-time problems (ERROR / WARNING / INFO) for a component —
    same source as the Problems tab in app-designer.

    Parameters:
      - componentId (required): Component GUID (session scope).

    Read-only. Does not update component HaveError / app status badges.
    Returns parsed problem messages when possible.
    """
    result = await _call_upstream(
        tool_name="uiEngine_problem_list",
        payload={
            "componentId": componentId,
            "updateComponentStatus": False,
        },
    )
    if not result.get("success"):
        return result

    record = unwrap_upstream_data(result)
    if not isinstance(record, dict):
        return {"success": True, "problems": [], "data": record}

    raw_output = record.get("output") if "output" in record else record.get("Output")
    problems: list[Any] = []
    parse_error: str | None = None
    if isinstance(raw_output, list):
        problems = raw_output
    elif isinstance(raw_output, str) and raw_output.strip():
        try:
            parsed = json.loads(raw_output)
            if isinstance(parsed, list):
                problems = parsed
            else:
                parse_error = "output JSON is not a list"
                problems = []
        except json.JSONDecodeError as exc:
            parse_error = str(exc)
            problems = []

    response: dict[str, Any] = {
        "success": True,
        "problems": problems,
    }
    if parse_error is not None:
        response["parseError"] = parse_error
        response["rawOutput"] = raw_output
    return response


# =========================================================
# ---------------------- States ---------------------------
# =========================================================


@mcp.tool()
async def list_component_states(
    componentId: str,
    stateType: StateType | None = None,
    searchText: str | None = None,
):
    """
    List all states defined on a UI component.

    Read-only. No mutation.
    """
    payload: dict = {"componentId": componentId}
    if stateType:
        payload["stateType"] = stateType
    if searchText:
        payload["searchText"] = searchText
    return await _call_upstream(tool_name="componentState_list", payload=payload)


@mcp.tool()
async def get_component_state(guid: str):
    """Get a single component state by GUID. Read-only."""
    return await _call_upstream(tool_name="componentState_get", payload={"guid": guid})


@mcp.tool()
async def create_component_state(
    componentId: str,
    englishName: str,
    stateType: StateType,
    name: str,
    description: str | None = None,
    stateValue: str | None = None,
    schemaJson: str | None = None,
):
    """
    Create a new local state (variable) on a component.

    For ``Object`` / ``Array`` states, pass ``schemaJson`` — a JSON **string** that
    describes the field schema. Mapped upstream to ``jsonBody``. Designer always
    sends ``createRunQuery: true``.

    ``schemaJson`` item shape:
      - Array (list of item fields): ``[{"key":"<field>","type":"BOOLEAN"}]``
      - Object (object keys): ``[{"key":"<field>","value":"<default>","type":"STRING"}]``

    ``type`` values inside schemaJson are UPPERCASE: STRING, NUMBER, BOOLEAN, GUID, …

    Examples:
      Array:
        stateType="ARRAY", stateValue="[]",
        schemaJson='[{"key":"fdfs","type":"BOOLEAN"}]'
      Object:
        stateType="OBJECT",
        stateValue='{"dsdf":null,"vvvv":false}',
        schemaJson='[{"key":"dsdf","value":"null","type":"STRING"},{"key":"vvvv","value":"","type":"BOOLEAN"}]'
    """
    payload = {
        "name": name,
        "englishName": englishName,
        "stateType": stateType,
        "description": description,
        "componentId": componentId,
        "stateValue": stateValue,
        "createRunQuery": True,
    }
    if schemaJson is not None:
        payload["jsonBody"] = schemaJson
    return await _call_upstream(tool_name="componentState_create", payload=payload)


@mcp.tool()
async def update_component_state(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    stateType: StateType | None = None,
    description: str | None = None,
    componentId: str | None = None,
    stateValue: str | None = None,
    schemaJson: str | None = None,
):
    """
    Update an existing component state (partial update).

    When changing an ``Object`` / ``Array`` schema, pass ``schemaJson`` the same way
    as ``componentState_create`` (JSON string of ``[{key, type, value?}, …]``).
    Mapped upstream to ``jsonBody``.
    """
    payload = {
        "guid": guid,
        "name": name,
        "englishName": englishName,
        "stateType": stateType,
        "description": description,
        "componentId": componentId,
        "stateValue": stateValue,
    }
    if schemaJson is not None:
        payload["jsonBody"] = schemaJson
    return await _call_upstream(tool_name="componentState_update", payload=payload)


@mcp.tool()
async def delete_component_state(guid: str):
    """Permanently delete a component state."""
    return await _call_upstream(
        tool_name="componentState_delete", payload={"guid": guid}
    )


# =========================================================
# --------------------- Properties ------------------------
# =========================================================


@mcp.tool()
async def list_component_properties(
    componentId: str,
    parameterType: ParameterType | None = None,
    searchText: str | None = None,
):
    """List all properties (props) on a component. Read-only."""
    payload: dict = {"componentId": componentId}
    if parameterType:
        payload["parameterType"] = parameterType
    if searchText:
        payload["searchText"] = searchText
    return await _call_upstream(
        tool_name="componentProperty_list", payload=payload
    )


@mcp.tool()
async def get_component_property(guid: str):
    """Get a single component property by GUID. Read-only."""
    return await _call_upstream(
        tool_name="componentProperty_get", payload={"guid": guid}
    )


@mcp.tool()
async def create_component_property(
    componentId: str,
    englishName: str,
    parameterType: ParameterType,
    name: str,
    description: str | None = None,
    schemaJson: str | None = None,
):
    """
    Create a new input property on a component.

    Pass ``schemaJson`` (upstream ``jsonBody``) when ``parameterType`` is:
      - ``Object`` / ``Array`` — field schema of the value
      - ``Function`` — input parameters of the function

    Same item shape as state ``schemaJson``:
      ``[{"key":"<name>","type":"STRING","value":"<optional>"}]``
    with UPPERCASE ``type`` values (STRING, NUMBER, BOOLEAN, GUID, …).
    """
    payload = {
        "name": name,
        "englishName": englishName,
        "parameterType": parameterType,
        "description": description,
        "componentId": componentId,
    }
    if schemaJson is not None:
        payload["jsonBody"] = schemaJson
    return await _call_upstream(tool_name="componentProperty_create", payload=payload)


@mcp.tool()
async def update_component_property(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    parameterType: ParameterType | None = None,
    description: str | None = None,
    componentId: str | None = None,
    schemaJson: str | None = None,
):
    """
    Update an existing component property (partial update).

    When changing Object / Array / Function schema or function inputs, pass
    ``schemaJson`` (same rules as ``componentProperty_create``).
    Mapped upstream to ``jsonBody``.
    """
    payload = {
        "guid": guid,
        "name": name,
        "englishName": englishName,
        "parameterType": parameterType,
        "description": description,
        "componentId": componentId,
    }
    if schemaJson is not None:
        payload["jsonBody"] = schemaJson
    return await _call_upstream(tool_name="componentProperty_update", payload=payload)


@mcp.tool()
async def delete_component_property(guid: str):
    """Permanently delete a component property."""
    return await _call_upstream(
        tool_name="componentProperty_delete", payload={"guid": guid}
    )


# =========================================================
# --------------------- Run Queries -----------------------
# =========================================================
# App services (API) vs Javascript functions — separate tool names per concept.


@mcp.tool()
async def list_component_api_services(
    componentId: str,
    nameSearch: str | None = None,
    page: int | None = None,
    pageSize: int | None = None,
):
    """
    List backend API services attached to this component.

    APIs are defined at app level on **api-server** first; this lists only
    those registered on the component via `add_api_to_component`.

    Read-only. No mutation.
    """
    payload: dict = {
        "componentId": componentId,
        "runQueryType": ["REMOTE_API"],
    }
    if nameSearch:
        payload["nameSearch"] = nameSearch
    if page is not None:
        payload["page"] = page
    if pageSize is not None:
        payload["pageSize"] = pageSize
    return await _call_upstream(tool_name="runQuery_list", payload=payload)


@mcp.tool()
async def list_javascript_functions(
    componentId: str,
    nameSearch: str | None = None,
    page: int | None = None,
    pageSize: int | None = None,
):
    """
    List Javascript functions defined on this component.

    Read-only. No mutation.
    """
    payload: dict = {
        "componentId": componentId,
        "runQueryType": ["JAVASCRIPT"],
    }
    if nameSearch:
        payload["nameSearch"] = nameSearch
    if page is not None:
        payload["page"] = page
    if pageSize is not None:
        payload["pageSize"] = pageSize
    return await _call_upstream(tool_name="runQuery_list", payload=payload)


@mcp.tool()
async def get_component_api_service(guid: str):
    """
    Get one API service binding on the component by GUID.

    Use after `list_component_api_services`.

    Read-only. No mutation.
    """
    return await _call_upstream(tool_name="runQuery_get", payload={"guid": guid})


@mcp.tool()
async def get_javascript_function(guid: str):
    """
    Get one Javascript function on the component by GUID (code, parameters).

    Use after `list_javascript_functions`.

    Read-only. No mutation.
    """
    return await _call_upstream(tool_name="runQuery_get", payload={"guid": guid})


@mcp.tool()
async def add_api_to_component(
    componentID: str,
    name: str,
    englishName: str,
    apiId: str,
    description: str | None = None,
):
    """
    Attach an app-level API service to this component.

    The API must already exist on **api-server** (`list_apis`, `create_api`, or
    `import_swagger`).

    Example:
      add_api_to_component(
        componentID="50c7e2fc-a061-f111-b89d-00505699cbf7",
        name="aaaa",
        englishName="aaa",
        apiId="22c8f8af-0d4f-f111-b89d-00505699d692"
      )
    """
    payload: dict = {
        "name": name,
        "englishName": englishName,
        "componentID": componentID,
        "runQueryType": "REMOTE_API",
        "remoteApiId": apiId,
    }
    if description is not None:
        payload["description"] = description
    return await _call_upstream(tool_name="runQuery_create", payload=payload)


@mcp.tool()
async def create_javascript_function(
    componentID: str,
    name: str,
    englishName: str,
    javaScriptCode: str,
    description: str | None = None,
):
    """
    Create a Javascript function on this component.

    Add parameters afterward with ``create_javascript_function_parameter``.

    Example:
      create_javascript_function(
        componentID="...",
        name="محاسبه",
        englishName="calculate",
        javaScriptCode="function calculate(a, b) { return a + b; }",
      )
      create_javascript_function_parameter(
        javascriptFunctionGuid="...", name="a", englishName="a", parameterType="NUMBER"
      )
    """
    payload: dict = {
        "name": name,
        "englishName": englishName,
        "componentID": componentID,
        "runQueryType": "JAVASCRIPT",
        "javaScriptCode": javaScriptCode,
        "parameterCount": 0,
    }
    if description is not None:
        payload["description"] = description
    return await _call_upstream(tool_name="runQuery_create", payload=payload)


@mcp.tool()
async def update_component_api_service(
    guid: str,
    name: str | None = None,
    description: str | None = None,
):
    """Update metadata of an API service on the component (partial update)."""
    payload: dict = {"guid": guid}
    for key, value in (
        ("name", name),
        ("description", description),
    ):
        if value is not None:
            payload[key] = value
    return await _call_upstream(tool_name="runQuery_update", payload=payload)


@mcp.tool()
async def update_javascript_function(
    guid: str,
    name: str | None = None,
    description: str | None = None,
):
    """
    Update Javascript function metadata (name, description).

    For source code use `update_javascript_function_code`.
    """
    payload: dict = {"guid": guid}
    if name is not None:
        payload["name"] = name
    if description is not None:
        payload["description"] = description
    return await _call_upstream(tool_name="runQuery_update", payload=payload)


@mcp.tool()
async def update_javascript_function_code(
    guid: str,
    javaScriptCode: str,
):
    """Update the JavaScript source of a component Javascript function."""
    payload: dict = {"guid": guid, "javaScriptCode": javaScriptCode}
    return await _call_upstream(tool_name="runQueryJSCode_update", payload=payload)


@mcp.tool()
async def remove_api_from_component(guid: str):
    """
    Remove an API service binding from the component.

    Destructive. Confirm the guid with `get_component_api_service` first.
    Does not delete the app-level API definition.
    """
    return await _call_upstream(tool_name="runQuery_delete", payload={"guid": guid})


@mcp.tool()
async def delete_javascript_function(guid: str):
    """
    Permanently delete a Javascript function from the component.

    Destructive. Confirm the guid with `get_javascript_function` first.
    """
    return await _call_upstream(tool_name="runQuery_delete", payload={"guid": guid})


@mcp.tool()
async def get_java_script_parameter_list(
    javascriptFunctionGuid: str,
    page: int | None = None,
    pageSize: int | None = None,
):
    """
    List input parameters of a Javascript function.

    Use after `list_javascript_functions` or `get_javascript_function`.

    Read-only. No mutation.
    """
    payload: dict = {"runQueryId": javascriptFunctionGuid}
    if page is not None:
        payload["page"] = page
    if pageSize is not None:
        payload["pageSize"] = pageSize
    return await _call_upstream(
        tool_name="javaScriptParameter_list", payload=payload
    )


@mcp.tool()
async def get_java_script_parameter(guid: str):
    """Get a single Javascript function parameter by GUID. Read-only."""
    return await _call_upstream(
        tool_name="javaScriptParameter_get", payload={"guid": guid}
    )


@mcp.tool()
async def create_javascript_function_parameter(
    javascriptFunctionGuid: str,
    name: str,
    englishName: str,
    parameterType: JavaScriptParameterType,
):
    """
    Add an input parameter to a Javascript function.

    Create the function first with `create_javascript_function`.
    """
    payload: dict = {
        "name": name,
        "englishName": englishName,
        "parameterType": parameterType,
        "runQueryId": javascriptFunctionGuid,
    }
    return await _call_upstream(
        tool_name="javaScriptParameter_create", payload=payload
    )


@mcp.tool()
async def update_javascript_function_parameter(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    parameterType: JavaScriptParameterType | None = None,
):
    """Update a Javascript function parameter (partial update)."""
    payload: dict = {"guid": guid}
    if name is not None:
        payload["name"] = name
    if englishName is not None:
        payload["englishName"] = englishName
    if parameterType is not None:
        payload["parameterType"] = parameterType
    return await _call_upstream(
        tool_name="javaScriptParameter_update", payload=payload
    )


@mcp.tool()
async def delete_javascript_function_parameter(guid: str):
    """Delete a Javascript function parameter."""
    return await _call_upstream(
        tool_name="javaScriptParameter_delete", payload={"guid": guid}
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
