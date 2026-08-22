"""Component-catalog MCP — pages, layouts, and the component catalog of an app.

Mount: /component-catalog/mcp
Single-component work: /component/mcp. Element tree: /element/mcp.
App entity (create/edit app): /app/mcp.
"""
import json
import uuid
from typing import Literal

from mcp.server.fastmcp import FastMCP

import settings
from core.create_envelope import with_created_resource
from core.upstream import call_upstream as _call_upstream, unwrap_upstream_data

mcp = FastMCP(
    settings.COMPONENT_CATALOG_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

ResourceType = Literal["PAGE", "LAYOUT", "NORMAL"]


def _path_to_segment(path: str) -> str:
    """Convert a route path like ``/product/:productId`` into Segment JSON.

    Mirrors the designer's UrlCreator:
      - a plain ``/part`` becomes a ``STATIC`` segment
      - a ``/:name`` part becomes a ``DYNAMIC`` segment (value = name w/o ``:``)
      - ``?a=b`` pairs become ``QUERY_STRING`` segments

    Returns a JSON string ready for the upstream ``segment`` field, e.g.::

        [{"id": "...", "type": "STATIC", "value": "product"},
         {"id": "...", "type": "DYNAMIC", "value": "productId"}]
    """
    segments: list[dict] = []
    path_part, _, query_part = path.partition("?")

    for raw in path_part.split("/"):
        seg = raw.strip()
        if not seg:
            continue
        if seg.startswith(":"):
            segments.append(
                {"id": str(uuid.uuid4()), "type": "DYNAMIC", "value": seg[1:]}
            )
        else:
            segments.append(
                {"id": str(uuid.uuid4()), "type": "STATIC", "value": seg}
            )

    if query_part:
        for pair in query_part.split("&"):
            if not pair:
                continue
            key, _, value = pair.partition("=")
            key = key.strip()
            if not key:
                continue
            segments.append(
                {
                    "id": str(uuid.uuid4()),
                    "type": "QUERY_STRING",
                    "value": key,
                    "queryValue": value,
                }
            )

    return json.dumps(segments, ensure_ascii=False)


# =========================================================
# --------------------- Page Tools ------------------------
# =========================================================


@mcp.tool()
async def list_pages(searchText: str | None = None):
    """
    List all pages in the current AppBuilder application.

    Pages are top-level routable screens. Use this first to find a page GUID
    before creating elements or wiring navigation.

    Parameters:
      - searchText (optional): Case-insensitive filter on name/englishName.

    Returns:
      {"success": true, "data": [...]}  — list of page records
      {"success": false, "error": "..."}

    Read-only. No mutation.
    """
    payload: dict = {}
    if searchText:
        payload["searchText"] = searchText
    return await _call_upstream(tool_name="page_list", payload=payload)


@mcp.tool()
async def get_page(guid: str):
    """
    Get a single page by its GUID.

    Use after list_pages when you need full metadata (name, englishName,
    description) for one page.

    Parameters:
      - guid (required): Page GUID.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}

    Read-only. No mutation.
    """
    return await _call_upstream(tool_name="page_get", payload={"guid": guid})


@mcp.tool()
async def create_page(
    englishName: str,
    path: str,
    name: str,
    description: str | None = None,
    listOfLayoutIds: list[str] | None = None,
):
    """
    Create a new page in the application.

    Pages are routable screens that host a root component tree. Create a page
    when the user asks for a new screen or route.

    Parameters:
      - englishName (required): Unique programmatic key (e.g. "home", "profile").
        Used in routing and code references.
      - path (required): Route path. Static parts and ":param" dynamic parts,
        e.g. "/product/:productId". Converted internally to the segment JSON.
      - name (required): Display label shown in the designer.
      - description (optional): Human-readable description.
      - listOfLayoutIds (optional): List of layout GUIDs this page should use.

    Example:
      create_page(
        englishName="productDetail",
        path="/product/:productId",
        name="Product Detail",
        description="Single product screen",
        listOfLayoutIds=["<layout-guid>"]
      )

    Returns:
      {"success": true, "data": {...}}  — includes new page guid
      {"success": false, "error": "..."}
    """
    payload = {
        "name": name,
        "englishName": englishName,
        "description": description,
        "segment": _path_to_segment(path),
    }
    if listOfLayoutIds is not None:
        payload["listOfLayoutIds"] = listOfLayoutIds
    result = await _call_upstream(tool_name="page_create", payload=payload)
    guid = unwrap_upstream_data(result)
    if isinstance(guid, str):
        return with_created_resource(result, "page", guid)
    return result


@mcp.tool()
async def update_page(
    guid: str,
    path: str,
    name: str | None = None,
    englishName: str | None = None,
    description: str | None = None,
    pageLayouts: list[str] | None = None,
):
    """
    Update an existing page (partial update).

    Only send fields you want to change. Omitted fields keep their current
    values on the server.

    Parameters:
      - guid (required): Page GUID to update.
      - path (required): Route path with static parts and ":param" dynamic
        parts, e.g. "/product/:productId". Converted internally to the segment
        JSON and always sent to the server.
      - name (optional): New display label.
      - englishName (optional): New programmatic key.
      - description (optional): New description text.
      - pageLayouts (optional): List of layout GUIDs this page should use.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}
    """
    payload = {
        "guid": guid,
        "name": name,
        "englishName": englishName,
        "description": description,
        "segment": _path_to_segment(path),
    }
    if pageLayouts is not None:
        payload["pageLayouts"] = pageLayouts
    return await _call_upstream(tool_name="page_update", payload=payload)


@mcp.tool()
async def delete_page(guid: str):
    """
    Permanently delete a page.

    Use when the user explicitly asks to remove a page. All components and
    elements on the page may be removed as well — prefer update over delete
    when unsure.

    Parameters:
      - guid (required): Page GUID to delete.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}

    Destructive. Cannot be undone.
    """
    return await _call_upstream(tool_name="page_delete", payload={"guid": guid})


# =========================================================
# --------------------- Layout Tools ----------------------
# =========================================================


@mcp.tool()
async def list_layouts(searchText: str | None = None):
    """
    List all layouts in the current AppBuilder application.

    Layouts define reusable page shells (header, sidebar, footer regions).
    Use this to find a layout GUID before assigning it to a page or component.

    Parameters:
      - searchText (optional): Case-insensitive filter on name/englishName.

    Returns:
      {"success": true, "data": [...]}  — list of layout records
      {"success": false, "error": "..."}

    Read-only. No mutation.
    """
    payload: dict = {}
    if searchText:
        payload["searchText"] = searchText
    return await _call_upstream(tool_name="layout_list", payload=payload)


@mcp.tool()
async def get_layout(guid: str):
    """
    Get a single layout by its GUID.

    Use after list_layouts when you need full metadata for one layout.

    Parameters:
      - guid (required): Layout GUID.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}

    Read-only. No mutation.
    """
    return await _call_upstream(tool_name="layout_get", payload={"guid": guid})


@mcp.tool()
async def create_layout(
    englishName: str,
    path: str,
    name: str,
    description: str | None = None,
    listOfPageIds: list[str] | None = None,
):
    """
    Create a new reusable layout.

    Layouts wrap common chrome around page content (navigation, sidebars).
    Create when the user asks for a new shared shell structure.

    Parameters:
      - englishName (required): Unique programmatic key (e.g. "mainLayout",
        "authLayout").
      - path (required): Route path with static parts and ":param" dynamic
        parts, e.g. "/product/:productId". Converted internally to the segment
        JSON.
      - name (required): Display label shown in the designer.
      - description (optional): Human-readable description.
      - listOfPageIds (optional): List of page GUIDs that should use this layout.

    Returns:
      {"success": true, "data": {...}}  — includes new layout guid
      {"success": false, "error": "..."}
    """
    payload = {
        "name": name,
        "englishName": englishName,
        "description": description,
        "segment": _path_to_segment(path),
    }
    if listOfPageIds is not None:
        payload["listOfPageIds"] = listOfPageIds
    result = await _call_upstream(tool_name="layout_create", payload=payload)
    guid = unwrap_upstream_data(result)
    if isinstance(guid, str):
        return with_created_resource(result, "layout", guid)
    return result


@mcp.tool()
async def update_layout(
    guid: str,
    path: str,
    name: str | None = None,
    englishName: str | None = None,
    description: str | None = None,
):
    """
    Update an existing layout (partial update).

    Only send fields you want to change. Omitted fields keep their current
    values on the server.

    Parameters:
      - guid (required): Layout GUID to update.
      - path (required): Route path with static parts and ":param" dynamic
        parts, e.g. "/product/:productId". Converted internally to the segment
        JSON and always sent to the server.
      - name (optional): New display label.
      - englishName (optional): New programmatic key.
      - description (optional): New description text.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}
    """
    payload = {
        "guid": guid,
        "name": name,
        "englishName": englishName,
        "description": description,
        "segment": _path_to_segment(path),
    }
    return await _call_upstream(tool_name="layout_update", payload=payload)


@mcp.tool()
async def delete_layout(guid: str):
    """
    Permanently delete a layout.

    Pages or components referencing this layout may break — confirm with the
    user before deleting.

    Parameters:
      - guid (required): Layout GUID to delete.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}

    Destructive. Cannot be undone.
    """
    return await _call_upstream(tool_name="layout_delete", payload={"guid": guid})


# =========================================================
# ------------------- Component Catalog -------------------
# =========================================================


@mcp.tool()
async def list_components(searchText: str | None = None):
    """
    List all UI components in the current AppBuilder application.

    Components are reusable building blocks that own an element tree, states,
    and properties. Use this to find a component GUID before element work.

    Parameters:
      - searchText (optional): Case-insensitive filter on name/englishName.

    Returns:
      {"success": true, "data": [...]}  — list of component records
      {"success": false, "error": "..."}

    Read-only. No mutation.
    """
    payload: dict = {}
    if searchText:
        payload["searchText"] = searchText
    return await _call_upstream(tool_name="componentOfApp_list", payload=payload)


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
async def create_component(
    englishName: str,
    name: str,
    description: str | None = None,
):
    """
    Create a new reusable UI component.

    A component owns its element tree, states, and input properties. Create
    when the user asks for a new reusable widget or section.

    Parameters:
      - englishName (required): Unique programmatic key. **Must** be PascalCase:
        letters only (A-Z, a-z) — no digits, spaces, underscores or symbols —
        and **start with an uppercase letter**. Length 3–120.
        Valid: "UserCard", "NavBar". Invalid: "userCard", "nav_bar", "card1".
        Convert non-conforming names before calling (e.g. "userCard" → "UserCard").
      - name (optional): Display label shown in the designer (any language).
      - description (optional): Human-readable description.

    Returns:
      {"success": true, "data": {...}}  — includes new component guid
      {"success": false, "error": "..."}
    """
    payload = {
        "name": name,
        "englishName": englishName,
        "description": description,
        "componentType": "None",
        "componentKind": "CUSTOM",
    }
    result = await _call_upstream(tool_name="componentOfApp_create", payload=payload)
    guid = unwrap_upstream_data(result)
    if isinstance(guid, str):
        return with_created_resource(result, "component", guid)
    return result


@mcp.tool()
async def delete_component(guid: str):
    """
    Permanently delete a component.

    All elements, states, and properties on the component are removed. Use only
    when the user explicitly asks to delete a component.

    Parameters:
      - guid (required): Component GUID to delete.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}

    Destructive. Cannot be undone.
    """
    return await _call_upstream(tool_name="componentOfApp_delete", payload={"guid": guid})


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
