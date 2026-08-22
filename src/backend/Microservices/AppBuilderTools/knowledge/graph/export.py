"""Export runtime knowledge graphs to Mermaid and JSON for inspection."""
from __future__ import annotations

import re
from typing import Any

from core.request_headers import incoming_mcp_headers
from knowledge.graph.app_graph import AppInstanceGraph
from knowledge.graph.cache import GraphCache
from knowledge.graph.component_graph import ComponentInstanceGraph

_MMD_ID_RE = re.compile(r"[^a-zA-Z0-9_]")


def _mmd_id(prefix: str, guid: str) -> str:
    short = _MMD_ID_RE.sub("", guid.replace("-", ""))[:12]
    return f"{prefix}_{short or 'x'}"


def session_info(scope: str, entity_id: str) -> dict[str, Any]:
    headers = incoming_mcp_headers()
    cache_key = GraphCache.scope_key(scope, entity_id)
    return {
        "scope": scope,
        "entityId": entity_id,
        "cacheKey": cache_key,
        "forwardHeaders": headers,
        "resourceRefId": headers.get("resource-ref-id"),
        "branchId": headers.get("branch-id"),
        "resourceType": headers.get("resource-type"),
        "hasCookie": bool(headers.get("Cookie")),
    }


def component_graph_to_json(graph: ComponentInstanceGraph) -> dict[str, Any]:
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []

    nodes.append(
        {
            "id": graph.component_id,
            "kind": "Component",
            "label": graph.component_meta.get("englishName")
            or graph.component_meta.get("name")
            or graph.component_id,
        }
    )

    for state in graph.states.values():
        nodes.append(
            {
                "id": state.guid,
                "kind": "State",
                "label": state.english_name or state.name,
                "stateType": state.state_type,
            }
        )
        edges.append(
            {
                "from": graph.component_id,
                "to": state.guid,
                "type": "HAS_STATE",
            }
        )

    for prop in graph.properties.values():
        nodes.append(
            {
                "id": prop.guid,
                "kind": "Property",
                "label": prop.english_name or prop.name,
                "parameterType": prop.parameter_type,
            }
        )
        edges.append(
            {
                "from": graph.component_id,
                "to": prop.guid,
                "type": "HAS_PROPERTY",
            }
        )

    for element in graph.elements.values():
        nodes.append(
            {
                "id": element.guid,
                "kind": "Element",
                "elementType": element.element_type,
                "label": element.english_name or element.name,
            }
        )
        edges.append(
            {
                "from": graph.component_id,
                "to": element.guid,
                "type": "OWNS_ELEMENT",
            }
        )
        if element.parent_guid and element.parent_guid in graph.elements:
            edges.append(
                {
                    "from": element.parent_guid,
                    "to": element.guid,
                    "type": "PARENT_OF",
                }
            )
        for binding in element.bindings:
            edges.append(
                {
                    "from": element.guid,
                    "to": binding.target_id,
                    "type": "BOUND_TO",
                    "attr": binding.attr_name,
                    "bindingType": binding.binding_type,
                }
            )
        for ev_guid in element.event_guids:
            if ev_guid in graph.events:
                ev = graph.events[ev_guid]
                nodes.append(
                    {
                        "id": ev.guid,
                        "kind": "Event",
                        "label": ev.event_type,
                        "elementGuid": ev.element_guid,
                    }
                )
                edges.append(
                    {
                        "from": element.guid,
                        "to": ev.guid,
                        "type": "HAS_EVENT",
                    }
                )

    return {
        "componentId": graph.component_id,
        "syncedAt": graph.synced_at,
        "nodeCount": len(nodes),
        "edgeCount": len(edges),
        "nodes": nodes,
        "edges": edges,
    }


def component_graph_to_mermaid(
    graph: ComponentInstanceGraph,
    *,
    include_bindings: bool = True,
    include_events: bool = True,
) -> str:
    lines = ["flowchart TB"]
    comp_label = (
        graph.component_meta.get("englishName")
        or graph.component_meta.get("name")
        or "component"
    )
    comp_id = _mmd_id("COMP", graph.component_id)
    lines.append(f'  {comp_id}["Component: {comp_label}"]')

    for state in graph.states.values():
        sid = _mmd_id("ST", state.guid)
        label = state.english_name or state.name or "state"
        lines.append(f'  {sid}["State: {label}"]')
        lines.append(f"  {comp_id} --> {sid}")

    for prop in graph.properties.values():
        pid = _mmd_id("PR", prop.guid)
        label = prop.english_name or prop.name or "property"
        lines.append(f'  {pid}["Property: {label}"]')
        lines.append(f"  {comp_id} --> {pid}")

    id_map: dict[str, str] = {graph.component_id: comp_id}
    for guid, element in graph.elements.items():
        eid = _mmd_id("EL", guid)
        id_map[guid] = eid
        label = element.english_name or element.name or element.element_type
        lines.append(f'  {eid}["{element.element_type}: {label}"]')

    for guid, element in graph.elements.items():
        eid = id_map[guid]
        if element.parent_guid and element.parent_guid in id_map:
            lines.append(f"  {id_map[element.parent_guid]} -->|PARENT_OF| {eid}")
        else:
            lines.append(f"  {comp_id} -->|root| {eid}")

    if include_bindings:
        for element in graph.elements.values():
            eid = id_map[element.guid]
            for binding in element.bindings:
                if binding.binding_type == "COMPONENT_STATE" and binding.target_id in graph.states:
                    sid = _mmd_id("ST", binding.target_id)
                    lines.append(
                        f"  {eid} -.->|{binding.attr_name}| {sid}"
                    )
                elif (
                    binding.binding_type == "COMPONENT_PARAMETER"
                    and binding.target_id in graph.properties
                ):
                    pid = _mmd_id("PR", binding.target_id)
                    lines.append(
                        f"  {eid} -.->|{binding.attr_name}| {pid}"
                    )

    if include_events:
        for ev in graph.events.values():
            if ev.element_guid not in id_map:
                continue
            evid = _mmd_id("EV", ev.guid)
            lines.append(f'  {evid}["Event: {ev.event_type}"]')
            lines.append(f"  {id_map[ev.element_guid]} --> {evid}")

    return "\n".join(lines)


def app_graph_to_mermaid(graph: AppInstanceGraph) -> str:
    lines = ["flowchart LR", '  APP["App Session"]']
    for page in graph.pages.values():
        pid = _mmd_id("PG", page.guid)
        label = page.english_name or page.name or "page"
        lines.append(f'  {pid}["Page: {label}"]')
        lines.append(f"  APP --> {pid}")

    for layout in graph.layouts.values():
        lid = _mmd_id("LY", layout.guid)
        label = layout.english_name or layout.name or "layout"
        lines.append(f'  {lid}["Layout: {label}"]')
        lines.append(f"  APP --> {lid}")

    for comp in graph.components.values():
        cid = _mmd_id("CP", comp.guid)
        label = comp.english_name or comp.name or "component"
        lines.append(f'  {cid}["Component: {label}"]')
        lines.append(f"  APP --> {cid}")

    return "\n".join(lines)


def app_graph_to_json(graph: AppInstanceGraph) -> dict[str, Any]:
    return {
        "syncedAt": graph.synced_at,
        "pages": [
            {"guid": p.guid, "name": p.name, "englishName": p.english_name}
            for p in graph.pages.values()
        ],
        "layouts": [
            {"guid": l.guid, "name": l.name, "englishName": l.english_name}
            for l in graph.layouts.values()
        ],
        "components": [
            {"guid": c.guid, "name": c.name, "englishName": c.english_name}
            for c in graph.components.values()
        ],
    }
