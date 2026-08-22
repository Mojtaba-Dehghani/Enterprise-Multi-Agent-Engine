"""In-memory knowledge graph over element registry types and relationships."""
from __future__ import annotations

import hashlib
import json
import logging
from functools import lru_cache
from typing import Any

import settings
from knowledge.graph.loader import build_registry_graph
from knowledge.graph.models import ElementTypeNode

logger = logging.getLogger(__name__)

_graph_singleton: "RegistryGraph | None" = None


def _registry_fingerprint() -> str:
    return hashlib.sha256(settings.ELEMENTS_REGISTRY_FILE.read_bytes()).hexdigest()


class RegistryGraph:
    """Static KG: element types, parent/child constraints, attribute schema."""

    def __init__(
        self,
        nodes: dict[str, ElementTypeNode],
    ) -> None:
        self._nodes = nodes
        self._registry_sha256 = _registry_fingerprint()
        self._lookup: dict[str, str] = {}
        for element_type in nodes:
            self._lookup[element_type.casefold()] = element_type

    @property
    def element_types(self) -> list[str]:
        return sorted(self._nodes)

    def status(self) -> dict[str, Any]:
        with_children = sum(
            1 for n in self._nodes.values() if n.children_rule != "NONE"
        )
        with_parent_rule = sum(1 for n in self._nodes.values() if n.allowed_parents)
        self_closing = sum(1 for n in self._nodes.values() if n.self_closing)
        return {
            "element_type_count": len(self._nodes),
            "with_children_rules": with_children,
            "with_parent_rules": with_parent_rule,
            "self_closing_count": self_closing,
            "registry_sha256": self._registry_sha256,
            "current_registry_sha256": _registry_fingerprint(),
            "stale": self._registry_sha256 != _registry_fingerprint(),
        }

    def resolve_type(self, name: str | None) -> str | None:
        if not name:
            return None
        if name in self._nodes:
            return name
        return self._lookup.get(name.casefold())

    def get_node(self, element_type: str) -> ElementTypeNode | None:
        canonical = self.resolve_type(element_type)
        if not canonical:
            return None
        return self._nodes.get(canonical)

    def _parent_allows_child(self, parent: ElementTypeNode, child_type: str) -> tuple[bool, str]:
        if parent.self_closing:
            return False, f"{parent.element_type} is selfClosing and cannot have children"

        if parent.children_rule == "NONE":
            return False, f"{parent.element_type} does not allow children"

        if parent.children_rule == "LIST":
            allowed = {self.resolve_type(t) or t for t in parent.allowed_children}
            canonical_child = self.resolve_type(child_type) or child_type
            if canonical_child not in allowed:
                allowed_list = ", ".join(sorted(parent.allowed_children))
                return (
                    False,
                    f"{parent.element_type} only allows children: {allowed_list}",
                )

        return True, ""

    def _child_allows_parent(self, child: ElementTypeNode, parent_type: str) -> tuple[bool, str]:
        if not child.allowed_parents:
            return True, ""

        canonical_parent = self.resolve_type(parent_type) or parent_type
        resolved_allowed = {
            self.resolve_type(p) or p for p in child.allowed_parents
        }
        if canonical_parent not in resolved_allowed:
            allowed_list = ", ".join(child.allowed_parents)
            return (
                False,
                f"{child.element_type} requires parent in: {allowed_list}",
            )
        return True, ""

    def can_place(
        self,
        child_element_type: str,
        parent_element_type: str | None,
    ) -> dict[str, Any]:
        child = self.get_node(child_element_type)
        if child is None:
            return {
                "valid": False,
                "childElementType": child_element_type,
                "parentElementType": parent_element_type,
                "reason": f"Unknown elementType: {child_element_type}",
            }

        canonical_child = child.element_type
        if parent_element_type is None:
            if child.allowed_parents:
                allowed_list = ", ".join(child.allowed_parents)
                return {
                    "valid": False,
                    "childElementType": canonical_child,
                    "parentElementType": None,
                    "reason": (
                        f"{canonical_child} cannot be a root element; "
                        f"requires parent in: {allowed_list}"
                    ),
                }
            return {
                "valid": True,
                "childElementType": canonical_child,
                "parentElementType": None,
                "reason": "",
            }

        parent = self.get_node(parent_element_type)
        if parent is None:
            return {
                "valid": False,
                "childElementType": canonical_child,
                "parentElementType": parent_element_type,
                "reason": f"Unknown parent elementType: {parent_element_type}",
            }

        canonical_parent = parent.element_type
        ok, reason = self._parent_allows_child(parent, canonical_child)
        if not ok:
            return {
                "valid": False,
                "childElementType": canonical_child,
                "parentElementType": canonical_parent,
                "reason": reason,
            }

        ok, reason = self._child_allows_parent(child, canonical_parent)
        if not ok:
            return {
                "valid": False,
                "childElementType": canonical_child,
                "parentElementType": canonical_parent,
                "reason": reason,
            }

        return {
            "valid": True,
            "childElementType": canonical_child,
            "parentElementType": canonical_parent,
            "reason": "",
        }

    def find_compatible_children(self, parent_element_type: str) -> dict[str, Any]:
        parent = self.get_node(parent_element_type)
        if parent is None:
            return {
                "success": False,
                "error": f"Unknown elementType: {parent_element_type}",
            }

        compatible: list[dict[str, Any]] = []
        incompatible_sample: list[dict[str, str]] = []

        for child_type in self.element_types:
            result = self.can_place(child_type, parent.element_type)
            if result["valid"]:
                node = self._nodes[child_type]
                compatible.append(
                    {
                        "elementType": child_type,
                        "selfClosing": node.self_closing,
                        "description": node.description,
                    }
                )
            elif len(incompatible_sample) < 5:
                incompatible_sample.append(
                    {
                        "elementType": child_type,
                        "reason": result["reason"],
                    }
                )

        return {
            "parentElementType": parent.element_type,
            "parentChildrenRule": parent.children_rule,
            "explicitAllowedChildren": parent.allowed_children,
            "compatibleCount": len(compatible),
            "compatible": compatible,
            "sampleIncompatible": incompatible_sample,
        }

    def find_compatible_parents(self, child_element_type: str) -> dict[str, Any]:
        child = self.get_node(child_element_type)
        if child is None:
            return {
                "success": False,
                "error": f"Unknown elementType: {child_element_type}",
            }

        compatible: list[dict[str, Any]] = []
        can_be_root = not bool(child.allowed_parents)

        for parent_type in self.element_types:
            result = self.can_place(child.element_type, parent_type)
            if result["valid"]:
                node = self._nodes[parent_type]
                compatible.append(
                    {
                        "elementType": parent_type,
                        "childrenRule": node.children_rule,
                        "description": node.description,
                    }
                )

        return {
            "childElementType": child.element_type,
            "requiredParents": child.allowed_parents,
            "canBeRoot": can_be_root,
            "compatibleParentCount": len(compatible),
            "compatibleParents": compatible,
        }

    def get_relationships(self, element_type: str) -> dict[str, Any]:
        node = self.get_node(element_type)
        if node is None:
            return {"success": False, "error": f"Unknown elementType: {element_type}"}

        children = self.find_compatible_children(node.element_type)
        parents = self.find_compatible_parents(node.element_type)

        return {
            "success": True,
            "node": node.to_summary(),
            "staticAttrs": [
                {
                    "name": a.name,
                    "type": a.attr_type,
                    "description": a.description,
                    "possibleValues": a.possible_values,
                }
                for a in node.static_attrs
            ],
            "dynamicAttrs": [
                {
                    "name": a.name,
                    "type": a.attr_type,
                    "description": a.description,
                }
                for a in node.dynamic_attrs
            ],
            "compatibleChildren": children.get("compatible", []),
            "compatibleParents": parents.get("compatibleParents", []),
            "canBeRoot": parents.get("canBeRoot", True),
            "package": {
                "path": node.package_path,
                "kdElementType": node.kd_element_type,
            },
        }


@lru_cache(maxsize=1)
def _load_graph_cached(registry_sha256: str) -> RegistryGraph:
    del registry_sha256  # cache key only
    registry = json.loads(
        settings.ELEMENTS_REGISTRY_FILE.read_text(encoding="utf-8-sig")
    )
    graph = build_registry_graph(registry)
    logger.info("Built element registry graph (%s types)", len(graph.element_types))
    return graph


def get_registry_graph() -> RegistryGraph:
    global _graph_singleton
    fingerprint = _registry_fingerprint()
    if _graph_singleton is not None and _graph_singleton._registry_sha256 == fingerprint:
        return _graph_singleton
    _graph_singleton = _load_graph_cached(fingerprint)
    return _graph_singleton


def reset_registry_graph() -> None:
    global _graph_singleton
    _graph_singleton = None
    _load_graph_cached.cache_clear()
