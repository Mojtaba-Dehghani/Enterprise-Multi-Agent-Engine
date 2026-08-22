"""Knowledge MCP — RAG + Element Registry Knowledge Graph.

Mount: /knowledge/mcp
"""
from __future__ import annotations

import json
from typing import Any

from mcp.server.fastmcp import FastMCP

import settings
from knowledge.graph.export import session_info
from knowledge.graph.instance import get_app_graph, get_component_graph, invalidate_app_graph, invalidate_component_graph
from knowledge.graph.registry import get_registry_graph
from knowledge.graph.validate import validate_element_tree
from knowledge.index import get_element_registry_index

mcp = FastMCP(
    settings.KNOWLEDGE_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)


def _ok(data: Any) -> dict[str, Any]:
    return {"success": True, "data": data}


def _err(message: str) -> dict[str, Any]:
    return {"success": False, "error": message}


def _coerce_tree_arg(tree: dict | list | str) -> dict | list:
    """Normalize Tree JSON for validate_element_tree_plan.

    Prefer a native object/list. Also accept a JSON string (models sometimes
    stringify large trees), which must decode to an object or array.
    """
    if isinstance(tree, str):
        parsed = json.loads(tree.strip())
        if not isinstance(parsed, (dict, list)):
            raise TypeError(
                "tree JSON string must decode to an object or array, "
                f"got {type(parsed).__name__}"
            )
        return parsed
    return tree


# ---------------------------------------------------------------------------
# RAG
# ---------------------------------------------------------------------------


@mcp.tool()
async def search_element_types(
    query: str,
    top_k: int | None = None,
    min_score: float | None = None,
):
    """
    Semantic search over the AppBuilder element registry (elements_registry.json).

    Use **first** when picking element types by natural-language intent.
    Then use graph tools (`can_place_element`, `validate_element_tree`) or
    `get_elementType_data(..., "full")` on element-server before mutations.

    Read-only.
    """
    try:
        index = await get_element_registry_index()
        data = await index.search(query, top_k=top_k, min_score=min_score)
        return _ok(data)
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def get_element_registry_index_status():
    """Status of the element registry RAG embedding index."""
    try:
        index = await get_element_registry_index()
        return _ok(index.status())
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def rebuild_element_registry_index():
    """Force rebuild of the element registry embedding index."""
    try:
        index = await get_element_registry_index()
        return _ok(await index.rebuild(force=True))
    except Exception as exc:
        return _err(str(exc))


# ---------------------------------------------------------------------------
# Knowledge Graph (static registry)
# ---------------------------------------------------------------------------


@mcp.tool()
async def get_registry_graph_status():
    """
    Summary of the element registry knowledge graph (type count, rules, staleness).

    Read-only.
    """
    try:
        graph = get_registry_graph()
        return _ok(graph.status())
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def get_element_type_relationships(element_type: str):
    """
    Full KG view for one elementType: parent/child rules, compatible types,
    static/dynamic attribute schema, package mapping.

    Use after `search_element_types` to understand where a type can be placed.

    Parameters:
      - element_type: Registry elementType (e.g. "LayoutCell", "Button").

    Read-only.
    """
    try:
        graph = get_registry_graph()
        data = graph.get_relationships(element_type)
        if not data.get("success", True):
            return _err(data.get("error", "unknown element type"))
        return _ok(data)
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def find_compatible_children(parent_element_type: str):
    """
    List all registry element types that may be placed as **direct children**
    of the given parent elementType.

  Example: find_compatible_children("Layout") → ["LayoutRow"]
           find_compatible_children("LayoutCell") → Button, TextField, ...

    Read-only.
    """
    try:
        graph = get_registry_graph()
        data = graph.find_compatible_children(parent_element_type)
        if data.get("success") is False:
            return _err(data.get("error", "unknown parent type"))
        return _ok(data)
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def find_compatible_parents(child_element_type: str):
    """
    List all registry element types that may parent the given child elementType,
    plus whether the child may be a root node.

    Example: find_compatible_parents("LayoutRow") → ["Layout"]
             find_compatible_parents("TabElement") → ["TabContainer"], canBeRoot=false

    Read-only.
    """
    try:
        graph = get_registry_graph()
        data = graph.find_compatible_parents(child_element_type)
        if data.get("success") is False:
            return _err(data.get("error", "unknown child type"))
        return _ok(data)
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def can_place_element(
    child_element_type: str,
    parent_element_type: str | None = None,
):
    """
    Check whether child_element_type may be placed under parent_element_type
    according to registry parent/child rules (both directions).

    Pass parent_element_type=null/omit to test root placement.

    Returns: {valid: bool, childElementType, parentElementType, reason}

    Read-only.
    """
    try:
        graph = get_registry_graph()
        return _ok(graph.can_place(child_element_type, parent_element_type))
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def validate_element_tree_plan(
    tree: dict | list | str,
    check_attributes: bool = True,
):
    """
    Validate an orchestrator **Tree JSON** plan against the registry knowledge graph.

    Checks:
      - known elementType on every node
      - parent/child compatibility (childrenElementTypes + parentElementTypes)
      - Layout grid hierarchy (Layout → LayoutRow → LayoutCell)
      - FORM fields require a FormLoader ancestor
      - selfClosing nodes must not have children
      - optional: attrs keys exist in static_attrs/dynamic_attrs (warnings)
      - LayoutRow: warn if LayoutCell `xs` values do not sum to 12

    Input `tree`: prefer a single node object or a list of root nodes. Each node:
      {"elementType": "...", "attrs": {...}, "children": [...]}

    Also accepts a JSON **string** of that object/list (models sometimes stringify
    large trees). Prefer passing a native object/list when the tool call allows it.

    Use **before** delegating to componentExecutor with create_nested_elements.
    Prefer ``check_attributes=true`` (default) for form plans.
    Create tools also hard-enforce placement at write time.

    Read-only.
    """
    try:
        graph = get_registry_graph()
        tree = _coerce_tree_arg(tree)
        result = validate_element_tree(
            graph,
            tree,
            check_attributes=check_attributes,
        )
        return _ok(result)
    except json.JSONDecodeError as exc:
        return _err(f"tree is not valid JSON: {exc}")
    except TypeError as exc:
        return _err(str(exc))
    except Exception as exc:
        return _err(str(exc))


# ---------------------------------------------------------------------------
# Knowledge Graph (dynamic — component instance)
# ---------------------------------------------------------------------------


@mcp.tool()
async def sync_component_graph(
    component_id: str,
    force: bool = False,
    include_events: bool = True,
):
    """
    Build or refresh the **component instance knowledge graph** from upstream.

    Loads component metadata, element tree, states, properties, data bindings,
    and (optionally) per-element events. Cached per app session (TTL).

    Call at the start of component-level design/debug sessions.

    Read-only.
    """
    try:
        graph = await get_component_graph(
            component_id,
            force=force,
            include_events=include_events,
        )
        return _ok(graph.status())
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def get_component_graph_summary(component_id: str):
    """
    Compact overview of a synced component graph: roots, states, properties, counts.

    Run `sync_component_graph` first if stale or never synced.

    Read-only.
    """
    try:
        graph = await get_component_graph(component_id)
        return _ok(graph.summary())
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def get_component_tree_overview(component_id: str, max_depth: int = 4):
    """
    Element tree hierarchy for a component (guid + elementType + children).

    Read-only. Canonical name — prefer this over `get_element_tree_overview`.
    """
    try:
        graph = await get_component_graph(component_id)
        data = graph.get_tree_overview(max_depth=max_depth)
        return _ok(data)
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def get_element_tree_overview(component_id: str, max_depth: int = 4):
    """
    Alias of `get_component_tree_overview` (identical result).

    Kept so agents that misspeak ``element`` vs ``component`` still hit the same
    hierarchy endpoint. Prefer `get_component_tree_overview` in new prompts/skills.

    Read-only.
    """
    return await get_component_tree_overview(component_id, max_depth)


@mcp.tool()
async def find_component_elements(
    component_id: str,
    element_type: str | None = None,
    search_text: str | None = None,
):
    """
    Search elements inside a component by type or free text (name, englishName, guid).

    Read-only.
    """
    try:
        graph = await get_component_graph(component_id)
        return _ok(
            {
                "componentId": component_id,
                "resultCount": len(
                    graph.find_elements(
                        element_type=element_type,
                        search_text=search_text,
                    )
                ),
                "results": graph.find_elements(
                    element_type=element_type,
                    search_text=search_text,
                ),
            }
        )
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def get_element_subgraph(
    component_id: str,
    element_guid: str,
    depth: int = 3,
):
    """
    Subgraph around one element: children, bindings, events (to given depth).

    Read-only.
    """
    try:
        graph = await get_component_graph(component_id)
        data = graph.get_element_subgraph(element_guid, depth=depth)
        if not data.get("success", True):
            return _err(data.get("error", "unknown element"))
        return _ok(data)
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def impact_analysis(
    component_id: str,
    target_type: str,
    target_guid: str,
):
    """
    Impact analysis before delete/update on a component instance.

    target_type: element | state | property | event
    target_guid: GUID of the entity

    Returns affected descendants, bindings, events, and risk level.

    Read-only.
    """
    try:
        allowed = {"element", "state", "property", "event"}
        if target_type not in allowed:
            return _err(f"target_type must be one of: {', '.join(sorted(allowed))}")
        graph = await get_component_graph(component_id)
        data = graph.impact_analysis(target_type, target_guid)  # type: ignore[arg-type]
        if not data.get("success", True):
            return _err(data.get("error", "impact analysis failed"))
        return _ok(data)
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def invalidate_component_graph_cache(component_id: str):
    """Drop cached component graph after mutations so next call re-syncs from upstream."""
    try:
        invalidate_component_graph(component_id)
        return _ok({"componentId": component_id, "invalidated": True})
    except Exception as exc:
        return _err(str(exc))


# ---------------------------------------------------------------------------
# Knowledge Graph (dynamic — app catalog)
# ---------------------------------------------------------------------------


@mcp.tool()
async def sync_app_graph(force: bool = False):
    """
    Build or refresh the **app catalog knowledge graph**: pages, layouts, components.

    Cached per app session (TTL). Use at app-level planning before create/delete.

    Read-only.
    """
    try:
        graph = await get_app_graph(force=force)
        return _ok(graph.status())
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def get_app_graph_summary():
    """
    Overview of synced app catalog: pages, layouts, components.

    Run `sync_app_graph` first if needed.

    Read-only.
    """
    try:
        graph = await get_app_graph()
        return _ok(graph.summary())
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def find_app_components(search_text: str | None = None):
    """Search components in the app catalog by name, englishName, or guid."""
    try:
        graph = await get_app_graph()
        results = graph.find_components(search_text)
        return _ok({"resultCount": len(results), "results": results})
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def find_app_pages(search_text: str | None = None):
    """Search pages in the app catalog."""
    try:
        graph = await get_app_graph()
        results = graph.find_pages(search_text)
        return _ok({"resultCount": len(results), "results": results})
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def impact_delete_component_preview(component_guid: str):
    """
    High-level impact preview before deleting a component from the catalog.

    For detailed element/state impact, sync that component's graph.

    Read-only.
    """
    try:
        graph = await get_app_graph()
        data = graph.impact_delete_component(component_guid)
        if not data.get("success", True):
            return _err(data.get("error", "unknown component"))
        return _ok(data)
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def invalidate_app_graph_cache():
    """Drop cached app catalog graph after catalog mutations."""
    try:
        invalidate_app_graph()
        return _ok({"invalidated": True})
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def get_knowledge_graph_session_info(
    scope: str = "component",
    entity_id: str | None = None,
):
    """
    Show which **request headers** scope the runtime graph cache for this session.

    The dynamic KG is keyed by: scope + entity_id + resource-ref-id + branch-id
    from forwarded MCP HTTP headers (same as the active AppBuilder app).

    scope: "component" (needs entity_id = component guid) or "app".
    """
    try:
        if scope == "app":
            return _ok(session_info("app", "catalog"))
        if scope == "component":
            if not entity_id:
                return _err("entity_id (component guid) is required when scope=component")
            return _ok(session_info("component", entity_id))
        return _err('scope must be "app" or "component"')
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def export_component_graph_diagram(
    component_id: str,
    format: str = "mermaid",
    include_bindings: bool = True,
    include_events: bool = True,
    force: bool = False,
):
    """
    **Visualize** the runtime component knowledge graph built for this session.

    Call after `sync_component_graph`. Returns:
      - format=mermaid → flowchart text (paste in Mermaid Live Editor or Markdown preview)
      - format=json → nodes + edges list for debugging tools

    Read-only.
    """
    try:
        graph = await get_component_graph(component_id, force=force)
        if format == "json":
            payload = graph.export_json()
            payload["session"] = session_info("component", component_id)
            return _ok(payload)
        if format == "mermaid":
            return _ok(
                {
                    "componentId": component_id,
                    "format": "mermaid",
                    "session": session_info("component", component_id),
                    "diagram": graph.export_mermaid(
                        include_bindings=include_bindings,
                        include_events=include_events,
                    ),
                }
            )
        return _err('format must be "mermaid" or "json"')
    except Exception as exc:
        return _err(str(exc))


@mcp.tool()
async def export_app_graph_diagram(format: str = "mermaid", force: bool = False):
    """
    **Visualize** the runtime app catalog graph (pages, layouts, components)
    for the current session headers.

    format: mermaid | json

    Read-only.
    """
    try:
        graph = await get_app_graph(force=force)
        if format == "json":
            payload = graph.export_json()
            payload["session"] = session_info("app", "catalog")
            return _ok(payload)
        if format == "mermaid":
            return _ok(
                {
                    "format": "mermaid",
                    "session": session_info("app", "catalog"),
                    "diagram": graph.export_mermaid(),
                }
            )
        return _err('format must be "mermaid" or "json"')
    except Exception as exc:
        return _err(str(exc))


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
