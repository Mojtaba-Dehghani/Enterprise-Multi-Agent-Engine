"""In-memory knowledge graph for one component instance (elements, states, bindings)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal

from knowledge.graph import upstream as up

BindingTargetType = Literal["COMPONENT_STATE", "COMPONENT_PARAMETER", "CONSTANT", "APP_ENVIRONMENT", "unknown"]


@dataclass
class BindingEdge:
    element_guid: str
    attr_name: str
    binding_type: BindingTargetType
    target_id: str | None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class ElementNode:
    guid: str
    element_type: str
    name: str | None
    english_name: str | None
    parent_guid: str | None
    child_guids: list[str] = field(default_factory=list)
    bindings: list[BindingEdge] = field(default_factory=list)
    event_guids: list[str] = field(default_factory=list)


@dataclass
class StateNode:
    guid: str
    english_name: str | None
    name: str | None
    state_type: str | None


@dataclass
class PropertyNode:
    guid: str
    english_name: str | None
    name: str | None
    parameter_type: str | None


@dataclass
class EventNode:
    guid: str
    element_guid: str
    event_type: str | None


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _binding_type(raw_type: str | None) -> BindingTargetType:
    mapping = {
        "componentState": "COMPONENT_STATE",
        "componentParameter": "COMPONENT_PARAMETER",
        "constant": "CONSTANT",
        "appEnvironment": "APP_ENVIRONMENT",
        "COMPONENT_STATE": "COMPONENT_STATE",
        "COMPONENT_PARAMETER": "COMPONENT_PARAMETER",
        "CONSTANT": "CONSTANT",
        "APP_ENVIRONMENT": "APP_ENVIRONMENT",
    }
    if raw_type in mapping:
        return mapping[raw_type]  # type: ignore[return-value]
    return "unknown"


def _extract_bindings(element_guid: str, attrs: dict[str, Any]) -> list[BindingEdge]:
    bindings: list[BindingEdge] = []
    for attr_name, value in attrs.items():
        if attr_name in {"rules", "validation"}:
            continue
        if not isinstance(value, dict):
            continue
        binding_type = _binding_type(value.get("type"))
        if binding_type == "unknown":
            continue
        content = value.get("content")
        target_id: str | None = None
        if isinstance(content, str):
            target_id = content
        elif content is not None:
            target_id = json.dumps(content, ensure_ascii=False)
        bindings.append(
            BindingEdge(
                element_guid=element_guid,
                attr_name=attr_name,
                binding_type=binding_type,
                target_id=target_id,
                raw=value,
            )
        )
    return bindings


class ComponentInstanceGraph:
    """Dynamic KG for a single component instance."""

    def __init__(self, component_id: str) -> None:
        self.component_id = component_id
        self.synced_at: str | None = None
        self.component_meta: dict[str, Any] = {}
        self.elements: dict[str, ElementNode] = {}
        self.states: dict[str, StateNode] = {}
        self.properties: dict[str, PropertyNode] = {}
        self.events: dict[str, EventNode] = {}
        self.root_element_guids: list[str] = []
        self._sync_errors: list[str] = []

    def status(self) -> dict[str, Any]:
        return {
            "componentId": self.component_id,
            "syncedAt": self.synced_at,
            "elementCount": len(self.elements),
            "stateCount": len(self.states),
            "propertyCount": len(self.properties),
            "eventCount": len(self.events),
            "bindingCount": sum(len(e.bindings) for e in self.elements.values()),
            "rootElementCount": len(self.root_element_guids),
            "syncErrors": self._sync_errors,
        }

    async def sync(self, *, include_events: bool = True) -> dict[str, Any]:
        self._sync_errors = []
        self.elements.clear()
        self.states.clear()
        self.properties.clear()
        self.events.clear()
        self.root_element_guids = []

        try:
            self.component_meta = await up.fetch_component(self.component_id)
        except Exception as exc:
            raise RuntimeError(f"Failed to load component {self.component_id}: {exc}") from exc

        for raw in await up.fetch_states(self.component_id):
            guid = str(raw.get("guid") or "")
            if not guid:
                continue
            self.states[guid] = StateNode(
                guid=guid,
                english_name=raw.get("englishName"),
                name=raw.get("name"),
                state_type=raw.get("stateType"),
            )

        for raw in await up.fetch_properties(self.component_id):
            guid = str(raw.get("guid") or "")
            if not guid:
                continue
            self.properties[guid] = PropertyNode(
                guid=guid,
                english_name=raw.get("englishName"),
                name=raw.get("name"),
                parameter_type=raw.get("parameterType"),
            )

        raw_elements = await up.fetch_elements(self.component_id)
        for raw in raw_elements:
            guid = str(raw.get("guid") or "")
            if not guid:
                continue
            element_text = up.parse_element_text(raw)
            attrs = element_text.get("attrs") or {}
            if not isinstance(attrs, dict):
                attrs = {}
            node = ElementNode(
                guid=guid,
                element_type=str(raw.get("controlType") or ""),
                name=raw.get("name"),
                english_name=raw.get("englishName"),
                parent_guid=raw.get("parentElementId"),
                bindings=_extract_bindings(guid, attrs),
            )
            self.elements[guid] = node

        for node in self.elements.values():
            if node.parent_guid and node.parent_guid in self.elements:
                self.elements[node.parent_guid].child_guids.append(node.guid)
            elif not node.parent_guid:
                self.root_element_guids.append(node.guid)

        if include_events:
            for guid, node in list(self.elements.items()):
                try:
                    events = await up.fetch_element_events(guid, self.component_id)
                except Exception as exc:
                    self._sync_errors.append(f"events:{guid}:{exc}")
                    continue
                for ev in events:
                    ev_guid = str(ev.get("guid") or "")
                    if not ev_guid:
                        continue
                    event_node = EventNode(
                        guid=ev_guid,
                        element_guid=guid,
                        event_type=ev.get("eventType"),
                    )
                    self.events[ev_guid] = event_node
                    node.event_guids.append(ev_guid)

        self.synced_at = _utc_now()
        return self.status()

    def summary(self) -> dict[str, Any]:
        return {
            "component": {
                "guid": self.component_id,
                "name": self.component_meta.get("name"),
                "englishName": self.component_meta.get("englishName"),
                "description": self.component_meta.get("description"),
            },
            "counts": self.status(),
            "rootElements": [
                self._element_brief(g) for g in self.root_element_guids if g in self.elements
            ],
            "states": [
                {
                    "guid": s.guid,
                    "englishName": s.english_name,
                    "name": s.name,
                    "stateType": s.state_type,
                }
                for s in self.states.values()
            ],
            "properties": [
                {
                    "guid": p.guid,
                    "englishName": p.english_name,
                    "name": p.name,
                    "parameterType": p.parameter_type,
                }
                for p in self.properties.values()
            ],
        }

    def _element_brief(self, guid: str) -> dict[str, Any]:
        node = self.elements[guid]
        return {
            "guid": node.guid,
            "elementType": node.element_type,
            "name": node.name,
            "englishName": node.english_name,
            "parentGuid": node.parent_guid,
            "childCount": len(node.child_guids),
            "eventCount": len(node.event_guids),
            "bindingCount": len(node.bindings),
        }

    def find_elements(
        self,
        *,
        element_type: str | None = None,
        search_text: str | None = None,
    ) -> list[dict[str, Any]]:
        needle = (search_text or "").strip().casefold()
        results: list[dict[str, Any]] = []
        for node in self.elements.values():
            if element_type and node.element_type != element_type:
                continue
            if needle:
                hay = " ".join(
                    filter(
                        None,
                        [
                            node.element_type,
                            node.name,
                            node.english_name,
                            node.guid,
                        ],
                    )
                ).casefold()
                if needle not in hay:
                    continue
            results.append(self._element_brief(node.guid))
        return results

    def get_element_subgraph(self, element_guid: str, *, depth: int = 3) -> dict[str, Any]:
        if element_guid not in self.elements:
            return {"success": False, "error": f"Unknown element guid: {element_guid}"}

        visited: set[str] = set()

        def walk(guid: str, level: int) -> dict[str, Any]:
            visited.add(guid)
            node = self.elements[guid]
            payload = self._element_brief(guid)
            payload["bindings"] = [
                {
                    "attr": b.attr_name,
                    "type": b.binding_type,
                    "targetId": b.target_id,
                }
                for b in node.bindings
            ]
            payload["events"] = [
                {
                    "guid": ev_guid,
                    "eventType": self.events[ev_guid].event_type,
                }
                for ev_guid in node.event_guids
                if ev_guid in self.events
            ]
            if level < depth:
                payload["children"] = [
                    walk(child, level + 1)
                    for child in node.child_guids
                    if child in self.elements
                ]
            return payload

        return {
            "success": True,
            "componentId": self.component_id,
            "root": walk(element_guid, 0),
            "visitedCount": len(visited),
        }

    def impact_analysis(
        self,
        target_type: Literal["element", "state", "property", "event"],
        target_guid: str,
    ) -> dict[str, Any]:
        if target_type == "element":
            return self._impact_element(target_guid)
        if target_type == "state":
            return self._impact_state(target_guid)
        if target_type == "property":
            return self._impact_property(target_guid)
        if target_type == "event":
            return self._impact_event(target_guid)
        return {"success": False, "error": f"Unknown target_type: {target_type}"}

    def _impact_element(self, element_guid: str) -> dict[str, Any]:
        if element_guid not in self.elements:
            return {"success": False, "error": f"Unknown element: {element_guid}"}
        node = self.elements[element_guid]

        def collect_descendants(guid: str) -> list[str]:
            acc: list[str] = []
            for child in self.elements[guid].child_guids:
                acc.append(child)
                acc.extend(collect_descendants(child))
            return acc

        descendants = collect_descendants(element_guid)
        affected_events = [
            ev_guid
            for guid in [element_guid, *descendants]
            for ev_guid in self.elements[guid].event_guids
        ]
        return {
            "success": True,
            "targetType": "element",
            "targetGuid": element_guid,
            "elementType": node.element_type,
            "descendantElements": descendants,
            "affectedEvents": affected_events,
            "risk": "high" if descendants or affected_events else "medium",
            "message": (
                f"Deleting {node.element_type} removes {len(descendants)} descendants "
                f"and {len(affected_events)} events."
            ),
        }

    def _impact_state(self, state_guid: str) -> dict[str, Any]:
        if state_guid not in self.states:
            return {"success": False, "error": f"Unknown state: {state_guid}"}
        usages: list[dict[str, Any]] = []
        for node in self.elements.values():
            for binding in node.bindings:
                if binding.binding_type == "COMPONENT_STATE" and binding.target_id == state_guid:
                    usages.append(
                        {
                            "elementGuid": node.guid,
                            "elementType": node.element_type,
                            "attr": binding.attr_name,
                        }
                    )
        return {
            "success": True,
            "targetType": "state",
            "targetGuid": state_guid,
            "stateEnglishName": self.states[state_guid].english_name,
            "elementBindings": usages,
            "risk": "high" if usages else "low",
            "message": (
                f"State used by {len(usages)} element attribute bindings."
                if usages
                else "No element bindings reference this state."
            ),
        }

    def _impact_property(self, property_guid: str) -> dict[str, Any]:
        if property_guid not in self.properties:
            return {"success": False, "error": f"Unknown property: {property_guid}"}
        usages: list[dict[str, Any]] = []
        for node in self.elements.values():
            for binding in node.bindings:
                if (
                    binding.binding_type == "COMPONENT_PARAMETER"
                    and binding.target_id == property_guid
                ):
                    usages.append(
                        {
                            "elementGuid": node.guid,
                            "elementType": node.element_type,
                            "attr": binding.attr_name,
                        }
                    )
        return {
            "success": True,
            "targetType": "property",
            "targetGuid": property_guid,
            "propertyEnglishName": self.properties[property_guid].english_name,
            "elementBindings": usages,
            "risk": "high" if usages else "low",
            "message": (
                f"Property used by {len(usages)} element bindings."
                if usages
                else "No element bindings reference this property."
            ),
        }

    def _impact_event(self, event_guid: str) -> dict[str, Any]:
        if event_guid not in self.events:
            return {"success": False, "error": f"Unknown event: {event_guid}"}
        ev = self.events[event_guid]
        element = self.elements.get(ev.element_guid)
        return {
            "success": True,
            "targetType": "event",
            "targetGuid": event_guid,
            "eventType": ev.event_type,
            "elementGuid": ev.element_guid,
            "elementType": element.element_type if element else None,
            "risk": "low",
            "message": "Deleting event removes one interaction handler only.",
        }

    def find_state_usages(self, state_guid: str) -> dict[str, Any]:
        return self._impact_state(state_guid)

    def get_tree_overview(self, *, max_depth: int = 4) -> dict[str, Any]:
        def build(guid: str, depth: int) -> dict[str, Any]:
            node = self.elements[guid]
            item = {
                "guid": guid,
                "elementType": node.element_type,
                "name": node.name,
                "englishName": node.english_name,
            }
            if depth < max_depth:
                item["children"] = [
                    build(child, depth + 1)
                    for child in node.child_guids
                    if child in self.elements
                ]
            return item

        return {
            "componentId": self.component_id,
            "roots": [build(g, 0) for g in self.root_element_guids if g in self.elements],
        }

    def export_json(self) -> dict[str, Any]:
        from knowledge.graph.export import component_graph_to_json

        return component_graph_to_json(self)

    def export_mermaid(
        self,
        *,
        include_bindings: bool = True,
        include_events: bool = True,
    ) -> str:
        from knowledge.graph.export import component_graph_to_mermaid

        return component_graph_to_mermaid(
            self,
            include_bindings=include_bindings,
            include_events=include_events,
        )
