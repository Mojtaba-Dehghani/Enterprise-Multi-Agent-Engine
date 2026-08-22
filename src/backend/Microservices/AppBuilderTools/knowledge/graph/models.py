"""Data models for the element registry knowledge graph."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

ChildrenRule = Literal["ALL", "NONE", "LIST"]


@dataclass(frozen=True)
class AttributeNode:
    name: str
    attr_type: str
    description: str
    possible_values: list[Any] | None = None
    binding: Literal["static", "dynamic"] = "static"


@dataclass
class ElementTypeNode:
    element_type: str
    description: str
    self_closing: bool
    children_rule: ChildrenRule
    allowed_children: list[str] = field(default_factory=list)
    allowed_parents: list[str] = field(default_factory=list)
    category: str | None = None
    requires_form_loader_ancestor: bool = False
    static_attrs: list[AttributeNode] = field(default_factory=list)
    dynamic_attrs: list[AttributeNode] = field(default_factory=list)
    package_path: str | None = None
    kd_element_type: str | None = None

    def static_attr_names(self) -> set[str]:
        return {a.name for a in self.static_attrs}

    def dynamic_attr_names(self) -> set[str]:
        return {a.name for a in self.dynamic_attrs}

    def to_summary(self) -> dict[str, Any]:
        return {
            "elementType": self.element_type,
            "description": self.description,
            "selfClosing": self.self_closing,
            "childrenRule": self.children_rule,
            "allowedChildren": self.allowed_children,
            "allowedParents": self.allowed_parents,
            "category": self.category,
            "requiresFormLoaderAncestor": self.requires_form_loader_ancestor,
            "staticAttrNames": sorted(self.static_attr_names()),
            "dynamicAttrNames": sorted(self.dynamic_attr_names()),
        }
