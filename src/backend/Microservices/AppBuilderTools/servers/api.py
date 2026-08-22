"""API MCP — backend service lifecycle.

Mount: /api/mcp

Manages the API entities of an app: the backend services that pages
and components call. Supports listing/reading, single create/update/delete, and
bulk import from an OpenAPI 3 (Swagger) document.
"""
from __future__ import annotations

import json
from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

import settings
from core import operation_group as og
from core.swagger import (
    API_LEVEL_EXTERNAL,
    AUTH_NONE,
    build_remote_api_list_input,
    build_simple_parameters,
    static_domain,
)
from core.swagger import _convert_path_to_segments  # internal helper, reused intentionally
from core.upload_client import UploadFetchError, fetch_session_text
from core.upstream import call_upstream as _call_upstream, unwrap_upstream_data
from core.create_envelope import with_created_resource

mcp = FastMCP(
    settings.REMOTE_API_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

# Upstream MCP SCREAMING_SNAKE_CASE enums.
# Note: "NO_AUTHENICATION" is intentionally misspelled to match the schema.
AuthenticationType = Literal[
    "NO_AUTHENICATION", "TOKEN_AUTHENTICATION", "BASIC_AUTHENTICATION"
]
ApiMethodKind = Literal["GET", "POST", "PUT", "DELETE", "PATCH"]
ApiType = Literal["REST", "GRAPH_QL", "GRPC"]
OutputKind = Literal["OBJECT", "LIST_OBJECT", "STANDARD_TYPE", "ENUM"]
StandardType = Literal["STRING", "INTEGER", "BOOLEAN"]
ParameterKind = Literal["INPUT", "OUTPUT"]
ParameterBindingKind = Literal["HEADER", "URL", "BODY", "DYNAMIC", "AUTHENTICATION"]
ParameterOutputKind = Literal["STANDARD_TYPE", "OBJECT", "LIST_OBJECT", "ENUM"]
CollectionType = Literal["SINGLE", "LIST", "ARRAY", "REGULAR_LIST"]


# =========================================================
# ------------------------- Reads -------------------------
# =========================================================


@mcp.tool()
async def list_apis(
    name: str | None = None,
    englishName: str | None = None,
    nameSearch: str | None = None,
    page: int | None = None,
    pageSize: int | None = None,
):
    """
    List backend API services registered in the current app.

    Use this first to discover an existing service GUID before reading, editing
    or deleting it.

    Parameters (all optional):
      - name: filter by display name.
      - englishName: filter by programmatic key.
      - nameSearch: free-text search over names.
      - page / pageSize: pagination.

    Returns:
      {"success": true, "data": {"totalCount": n, "items": [...]}}
      {"success": false, "error": "..."}

    Read-only. No mutation.
    """
    payload: dict[str, Any] = {}
    if name:
        payload["name"] = name
    if englishName:
        payload["englishName"] = englishName
    if nameSearch:
        payload["nameSearch"] = nameSearch
    if page is not None:
        payload["page"] = page
    if pageSize is not None:
        payload["pageSize"] = pageSize
    return await _call_upstream(tool_name="remoteApi_list", payload=payload)


@mcp.tool()
async def get_api(guid: str):
    """
    Get a single API service by its GUID.

    Use after list_apis when you need full metadata (path, method,
    parameters, authentication) for one service.

    Parameters:
      - guid (required): API service GUID.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}

    Read-only. No mutation.
    """
    return await _call_upstream(tool_name="remoteApi_get", payload={"guid": guid})




@mcp.tool()
async def get_api_parameter_list(
    apiId: str,
    parameterKind: ParameterKind = "OUTPUT",
    parameterBindingKind: ParameterBindingKind | None = None,
    parentParameterGuid: str | None = None,
):
    """
    List parameters defined on an app-level API.

    Parameters:
      - apiId (required): API GUID (from `list_apis` / `get_api`).
      - parameterKind: `Input` (request) or `Output` (response). Default `Output`.
      - parameterBindingKind: only for `Input` — where the field is sent:
        `Header`, `Url`, `Body`, `Dynamic`, or `Authentication`.
      - parentParameterGuid: filter children of a nested object/list field.

    Read-only. No mutation.
    """
    payload: dict[str, Any] = {
        "remoteApiGuid": apiId,
        "parameterKind": parameterKind,
    }
    if parameterBindingKind is not None:
        payload["parameterBindingKind"] = parameterBindingKind
    if parentParameterGuid:
        payload["parentParameterGuid"] = parentParameterGuid
    return await _call_upstream(
        tool_name="remoteApiParameter_list", payload=payload
    )


@mcp.tool()
async def get_api_parameter(guid: str):
    """
    Get a single API parameter (input or output field) by GUID.

    Use after `get_api_parameter_list` when you need full metadata for
    one field (kind, binding, collection type, parent).

    Read-only. No mutation.
    """
    return await _call_upstream(
        tool_name="remoteApiParameter_get", payload={"guid": guid}
    )


@mcp.tool()
async def create_api_parameter(
    apiId: str,
    name: str,
    englishName: str,
    parameterKind: ParameterKind,
    parameterBindingKind: ParameterBindingKind | None = None,
    parentParameterGuid: str | None = None,
    description: str | None = None,
    outputKind: ParameterOutputKind | None = None,
    collectionType: CollectionType | None = None,
    standardType: StandardType | None = None,
    isRequired: bool | None = None,
    enumText: str | None = None,
):
    """
    Create one parameter on an app-level API.

    `parameterKind`:
      - `Output` — response field (schema tree via `parentParameterGuid`).
      - `Input` — request field; requires `parameterBindingKind`.

    `parameterBindingKind` (Input only):
      `Header` | `Url` | `Body` | `Dynamic` | `Authentication`

    For typed Output/Input scalar fields set `outputKind=StandardType` and
    `standardType` (`String` / `Integer` / `Boolean`). For objects use
    `outputKind=Object`; for arrays of objects `ListObject` + `collectionType`.

    Returns new parameter GUID in `data`.
    """
    if parameterKind == "INPUT" and not parameterBindingKind:
        return {
            "success": False,
            "error": "parameterBindingKind is required when parameterKind is Input",
        }
    if parameterKind == "OUTPUT" and parameterBindingKind:
        return {
            "success": False,
            "error": "parameterBindingKind applies only to Input parameters",
        }

    payload: dict[str, Any] = {
        "remoteApiGuid": apiId,
        "name": name,
        "englishName": englishName,
        "parameterKind": parameterKind,
    }
    if parameterBindingKind:
        payload["parameterBindingKind"] = parameterBindingKind
    if parentParameterGuid:
        payload["parentParameterGuid"] = parentParameterGuid
    if description is not None:
        payload["description"] = description
    if outputKind is not None:
        payload["outputKind"] = outputKind
    if collectionType is not None:
        payload["collectionType"] = collectionType
    if standardType is not None:
        if parameterKind == "INPUT":
            payload["inputParameterKind"] = standardType
        else:
            payload["outputParameterKind"] = standardType
    if isRequired is not None:
        payload["isRequired"] = isRequired
    if enumText is not None:
        payload["enumText"] = enumText

    return await _call_upstream(
        tool_name="remoteApiParameter_create", payload=payload
    )


@mcp.tool()
async def update_api_parameter(
    guid: str,
    apiId: str,
    name: str | None = None,
    description: str | None = None,
    parentParameterGuid: str | None = None,
    outputKind: ParameterOutputKind | None = None,
    collectionType: CollectionType | None = None,
    inputStandardType: StandardType | None = None,
    outputStandardType: StandardType | None = None,
    isRequired: bool | None = None,
    enumText: str | None = None,
    inputTypeName: str | None = None,
):
    """
    Update an existing API parameter (partial update).

    `guid` — parameter to update (from `get_api_parameter_list`).
    `apiId` — owning API GUID (`remoteApiId` upstream).

    Only send fields you want to change. Parameter kind and binding kind
    are fixed at create time.
    """
    payload: dict[str, Any] = {"guid": guid, "remoteApiId": apiId}
    if name is not None:
        payload["name"] = name
    if description is not None:
        payload["description"] = description
    if parentParameterGuid is not None:
        payload["parentParameterGuid"] = parentParameterGuid
    if outputKind is not None:
        payload["outputKind"] = outputKind
    if collectionType is not None:
        payload["collectionType"] = collectionType
    if inputStandardType is not None:
        payload["inputParameterKind"] = inputStandardType
    if outputStandardType is not None:
        payload["outputParameterKind"] = outputStandardType
    if isRequired is not None:
        payload["isRequired"] = isRequired
    if enumText is not None:
        payload["enumText"] = enumText
    if inputTypeName is not None:
        payload["inputTypeName"] = inputTypeName

    return await _call_upstream(
        tool_name="remoteApiParameter_update", payload=payload
    )


@mcp.tool()
async def delete_api_parameter(guid: str, apiId: str | None = None):
    """
    Delete an API parameter by GUID.

    Confirm with `get_api_parameter` first. Deleting a parent removes its
    role in the schema tree — check dependents via `get_api_parameter_list`.

    Parameters:
      - guid (required): parameter GUID.
      - apiId (optional): owning API GUID (`remoteApiId` upstream).
    """
    payload: dict[str, Any] = {"guid": guid}
    if apiId:
        payload["remoteApiId"] = apiId
    return await _call_upstream(
        tool_name="remoteApiParameter_delete", payload=payload
    )


# =========================================================
# ----------------------- Mutations -----------------------
# =========================================================


@mcp.tool()
async def create_api(
    name: str,
    englishName: str,
    apiPath: str,
    apiMethodKind: ApiMethodKind,
    description: str | None = None,
    baseUrl: str | None = None,
    operationGroupId: str | None = None,
    authenticationType: AuthenticationType = "NO_AUTHENICATION",
    apiType: ApiType = "REST",
    outputKind: OutputKind = "OBJECT",
    standardOutputKind: StandardType = "STRING",
    queryParams: list[str] | None = None,
    bodyParams: dict[str, str] | None = None,
):
    """
    Create a single backend API service.

    Use when the user describes one service to add. For importing many services
    from a Swagger/OpenAPI file, use import_swagger instead.

    Keep inputs simple — the tool handles all the structural details:
      - path parameters are derived automatically from dynamic segments in
        apiPath (both "{id}" and ":id" styles supported),
      - baseUrl is a plain URL string; it is wrapped into the required domain
        descriptor for you.

    Parameters:
      - name (required): display label.
      - englishName (required): unique programmatic key.
      - apiPath (required): URL path, e.g. "/users/{id}" or "/users/:id".
      - apiMethodKind (required): Get/Post/Put/Delete/Patch.
      - description (optional): human-readable summary.
      - baseUrl (optional): plain base/host URL, e.g. "https://api.example.com".
        Used only when operationGroupId is not provided.
      - operationGroupId (optional): attach to an existing operation group
        (overrides baseUrl; forces authenticationType = NoAuthenication).
      - authenticationType (optional): default NoAuthenication.
      - apiType (optional): Rest/GraphQl/Grpc. Default Rest.
      - outputKind (optional): response shape — Object/ListObject/StandardType/Enum.
        Default Object. Use ListObject for an array response, StandardType for a
        scalar (string/number/bool), Enum for an enum.
      - standardOutputKind (optional): scalar kind when outputKind is StandardType
        — String/Integer/Boolean. Default String.
      - queryParams (optional): list of query-string parameter names.
      - bodyParams (optional): {name: type} for request-body fields, where type
        is one of string/integer/boolean.

    Returns:
      {"success": true, "data": {...}}  — includes new service guid
      {"success": false, "error": "..."}
    """
    payload: dict[str, Any] = {
        "name": name,
        "englishName": englishName,
        "apiPath": json.dumps(_convert_path_to_segments(apiPath), ensure_ascii=False),
        "apiMethodName": englishName,
        "apiType": apiType,
        "apiMethodKind": apiMethodKind,
        "outputKind": outputKind,
        "standardOutputKind": standardOutputKind,
        "apiLevel": API_LEVEL_EXTERNAL,
        "parametersList": build_simple_parameters(
            apiPath, query_params=queryParams, body_params=bodyParams
        ),
    }
    if description is not None:
        payload["description"] = description
    if operationGroupId:
        payload["operationGroupId"] = operationGroupId
        payload["authenticationType"] = AUTH_NONE
    else:
        payload["authenticationType"] = authenticationType
        if baseUrl:
            payload["apiDomain"] = json.dumps(static_domain(baseUrl), ensure_ascii=False)
    result = await _call_upstream(tool_name="remoteApi_create", payload=payload)
    guid = unwrap_upstream_data(result)
    if isinstance(guid, str):
        return with_created_resource(result, "api", guid)
    return result


@mcp.tool()
async def update_api(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    description: str | None = None,
    apiPath: str | None = None,
    apiMethodKind: ApiMethodKind | None = None,
    authenticationType: AuthenticationType | None = None,
    baseUrl: str | None = None,
    operationGroupId: str | None = None,
):
    """
    Update an existing API service (partial update).

    Only send fields you want to change. Omitted fields keep their current
    server values. apiPath is re-parsed and baseUrl is wrapped for you.

    Parameters:
      - guid (required): API service GUID to update.
      - name / englishName / description (optional).
      - apiPath (optional): new URL path ("{id}" or ":id"); re-parsed into segments.
      - apiMethodKind (optional): new HTTP method.
      - authenticationType (optional).
      - baseUrl (optional): plain base/host URL; wrapped into the domain descriptor.
      - operationGroupId (optional): move to a different operation group.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}
    """
    payload: dict[str, Any] = {"guid": guid}
    if name is not None:
        payload["name"] = name
    if englishName is not None:
        payload["englishName"] = englishName
        payload["apiMethodName"] = englishName
    if description is not None:
        payload["description"] = description
    if apiPath is not None:
        payload["apiPath"] = json.dumps(_convert_path_to_segments(apiPath), ensure_ascii=False)
    if apiMethodKind is not None:
        payload["apiMethodKind"] = apiMethodKind
    if authenticationType is not None:
        payload["authenticationType"] = authenticationType
    if baseUrl is not None:
        payload["apiDomain"] = json.dumps(static_domain(baseUrl), ensure_ascii=False)
    if operationGroupId is not None:
        payload["operationGroupId"] = operationGroupId
    return await _call_upstream(tool_name="remoteApi_update", payload=payload)


@mcp.tool()
async def delete_api(guid: str):
    """
    Delete an API service by its GUID.

    Confirm the GUID with list_apis / get_api first; deletion is
    irreversible and may break pages/components that call the service.

    Parameters:
      - guid (required): API service GUID to delete.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}
    """
    return await _call_upstream(tool_name="remoteApi_delete", payload={"guid": guid})


# Previous signature (swagger-only). Kept for reference — do not delete.
# @mcp.tool()
# async def import_swagger(
#     swagger: dict | str,
#     baseUrl: str | None = None,
#     operationGroupId: str | None = None,
#     include: list[str] | None = None,
# ):
#     """
#     Bulk-import backend services from an OpenAPI 3 (Swagger) document.
#
#     Parses the spec into API definitions (paths, methods, parameters,
#     auth) and creates them in one batch — the agent/endpoint equivalent of the
#     Studio "batch import" form. Swagger/OpenAPI 2 is not supported.
#
#     Parameters:
#       - swagger (required): OpenAPI 3 spec as a JSON object or JSON string.
#       - baseUrl (optional): plain base/host URL used when no operation group.
#       - operationGroupId (optional): attach all imported services to this group
#         (overrides baseUrl; forces NoAuthenication).
#       - include (optional): subset filter — list of paths or "METHOD path"
#         entries. Omit to import every operation in the spec.
#
#     Returns:
#       {"success": true, "data": {...}}  — bulk create result
#       {"success": false, "error": "..."}
#     """
#     try:
#         payload = build_remote_api_list_input(
#             swagger,
#             api_domain=static_domain(baseUrl) if baseUrl else None,
#             operation_group_id=operationGroupId,
#             include=include,
#         )
#     except Exception as e:
#         return {"success": False, "error": f"Swagger parse failed: {e}"}
#     return await _call_upstream(tool_name="remoteApi_list_create", payload=payload)


@mcp.tool()
async def import_swagger(
    sessionId: str,
    baseUrl: str | None = None,
    operationGroupId: str | None = None,
    include: list[str] | None = None,
):
    """
    Bulk-import backend services from an OpenAPI 3 (Swagger) upload session.

    Loads the original file from upload-server by ``sessionId`` (no LLM
    re-serialization), parses paths/methods/parameters/auth, and creates them
    in one batch. Swagger/OpenAPI 2 is not supported.

    Use ``include`` to import only selected operations from a multi-endpoint
    spec. Never paste or regenerate OpenAPI JSON into this tool.

    Parameters:
      - sessionId (required): upload session id from the prompt. Tool fetches
        the file server-side.
      - baseUrl (optional): plain base/host URL used when no operation group.
      - operationGroupId (optional): attach all imported services to this group
        (overrides baseUrl; forces NoAuthenication).
      - include (optional): subset filter — list of paths or "METHOD path"
        entries. Omit to import every operation in the spec.

    Returns:
      {"success": true, "data": {...}}  — bulk create result
      {"success": false, "error": "..."}
    """
    sid = (sessionId or "").strip()
    if not sid:
        return {"success": False, "error": "sessionId is required"}

    try:
        spec = await fetch_session_text(sid)
    except UploadFetchError as e:
        return {"success": False, "error": f"Could not read uploaded file: {e}"}

    try:
        payload = build_remote_api_list_input(
            spec,
            api_domain=static_domain(baseUrl) if baseUrl else None,
            operation_group_id=operationGroupId,
            include=include,
        )
    except Exception as e:
        return {"success": False, "error": f"Swagger parse failed: {e}"}
    return await _call_upstream(tool_name="remoteApi_list_create", payload=payload)


# =========================================================
# -------------------- Operation Groups -------------------
# =========================================================
# An operation group bundles services that share a base URL + auth. APIs
# can be attached to a group via operationGroupId.


@mcp.tool()
async def list_operation_groups(
    name: str | None = None,
    page: int = 1,
    pageSize: int = 200,
):
    """
    List operation groups in the current app.

    Use this to discover an operation group GUID before attaching services to it
    (create_api / import_swagger with operationGroupId) or before
    updating/deleting a group.

    Parameters (all optional):
      - name: filter by display name.
      - page / pageSize: pagination (defaults 1 / 200).

    Returns:
      {"success": true, "data": {"items": [{guid, name, englishName, baseUrl,
       authorizationType, code}, ...]}}
      {"success": false, "error": "..."}

    Read-only. No mutation.
    """
    payload: dict[str, Any] = {"page": page, "pageSize": pageSize}
    if name:
        payload["name"] = name
    return await _call_upstream(tool_name="operationGroup_list", payload=payload)


@mcp.tool()
async def create_operation_group(
    name: str,
    englishName: str,
    baseUrl: str,
    authenticationType: AuthenticationType = AUTH_NONE,
    envKeyName: str | None = None,
    envGuid: str | None = None,
    envKeyValue: str | None = None,
):
    """
    Create an operation group (a shared base URL + auth for a set of services).

    Keep inputs simple — the tool builds the internal base-URL descriptor and the
    generated axios `code` for you.

    Parameters:
      - name (required): display label.
      - englishName (required): unique programmatic key (PascalCase).
      - baseUrl (required): plain base URL, e.g. "https://api.example.com".
        Ignored when envKeyName is provided.
      - authenticationType (optional): default NoAuthenication. With
        TokenAuthentication the generated code adds a Bearer header.
      - envKeyName (optional): use an app environment variable as the base URL
        instead of a static value; envGuid / envKeyValue are optional extras.

    Returns:
      {"success": true, "data": {...}}  — includes new operation group guid
      {"success": false, "error": "..."}
    """
    if envKeyName:
        domain = og.env_base_url(envKeyName, guid=envGuid, key_value=envKeyValue)
    else:
        domain = og.static_base_url(baseUrl)
    payload = og.build_create_input(name, englishName, domain, authenticationType)
    return await _call_upstream(tool_name="operationGroup_create", payload=payload)


@mcp.tool()
async def update_operation_group(
    guid: str,
    name: str,
    englishName: str,
    baseUrl: str,
    authenticationType: AuthenticationType = AUTH_NONE,
    envKeyName: str | None = None,
    envGuid: str | None = None,
    envKeyValue: str | None = None,
):
    """
    Update an operation group. Send the full desired state (resolve current
    values via list_operation_groups first). The tool rebuilds the base-URL
    descriptor and regenerates the axios `code`.

    Parameters:
      - guid (required): operation group GUID to update.
      - name / englishName / baseUrl (required): desired values.
      - authenticationType (optional): default NoAuthenication.
      - envKeyName / envGuid / envKeyValue (optional): env-variable base URL.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}
    """
    if envKeyName:
        domain = og.env_base_url(envKeyName, guid=envGuid, key_value=envKeyValue)
    else:
        domain = og.static_base_url(baseUrl)
    payload = og.build_create_input(name, englishName, domain, authenticationType)
    payload["guid"] = guid
    return await _call_upstream(tool_name="operationGroup_update", payload=payload)


@mcp.tool()
async def delete_operation_group(guid: str):
    """
    Delete an operation group by its GUID.

    Confirm the GUID with list_operation_groups first; services attached to the
    group may be affected.

    Parameters:
      - guid (required): operation group GUID to delete.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}
    """
    return await _call_upstream(
        tool_name="operationGroup_delete", payload={"guid": guid, "name": ""}
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
