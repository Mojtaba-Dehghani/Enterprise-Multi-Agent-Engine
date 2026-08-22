"""Build RegistryGraph from elements_registry.json."""
from __future__ import annotations

from typing import Any, TYPE_CHECKING

from knowledge.graph.models import AttributeNode, ElementTypeNode

if TYPE_CHECKING:
    from knowledge.graph.registry import RegistryGraph


def _parse_children_rule(raw: Any) -> tuple[str, list[str]]:
    if raw == "ALL":
        return "ALL", []
    if isinstance(raw, list):
        if not raw:
            return "NONE", []
        return "LIST", [str(item) for item in raw]
    return "NONE", []


def _parse_attrs(raw: list[dict[str, Any]] | None, binding: str) -> list[AttributeNode]:
    nodes: list[AttributeNode] = []
    for item in raw or []:
        name = item.get("name")
        if not name:
            continue
        nodes.append(
            AttributeNode(
                name=str(name),
                attr_type=str(item.get("type", "")),
                description=str(item.get("description") or ""),
                possible_values=item.get("possibleValues"),
                binding=binding,  # type: ignore[arg-type]
            )
        )
    return nodes


def _package_meta(element: dict[str, Any]) -> tuple[str | None, str | None]:
    default = element.get("defaultElementText") or {}
    dependency = default.get("dependency") or {}
    return dependency.get("path"), default.get("elementType")


def build_registry_graph(registry: dict[str, Any]) -> RegistryGraph:
    from knowledge.graph.registry import RegistryGraph

    elements = registry.get("elements") or []
    nodes: dict[str, ElementTypeNode] = {}

    for element in elements:
        element_type = element.get("elementType")
        if not element_type:
            continue
        children_rule, allowed_children = _parse_children_rule(
            element.get("childrenElementTypes")
        )
        parents = [str(p) for p in (element.get("parentElementTypes") or [])]
        package_path, kd_type = _package_meta(element)
        nodes[str(element_type)] = ElementTypeNode(
            element_type=str(element_type),
            description=str(element.get("description") or ""),
            self_closing=bool(element.get("selfClosing")),
            children_rule=children_rule,  # type: ignore[arg-type]
            allowed_children=allowed_children,
            allowed_parents=parents,
            category=element.get("category"),
            requires_form_loader_ancestor=bool(
                element.get("requiresFormLoaderAncestor")
            ),
            static_attrs=_parse_attrs(element.get("static_attrs"), "static"),
            dynamic_attrs=_parse_attrs(element.get("dynamic_attrs"), "dynamic"),
            package_path=package_path,
            kd_element_type=kd_type,
        )

    return RegistryGraph(nodes)
