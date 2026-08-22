"""Build searchable documents from elements_registry.json entries."""
from __future__ import annotations

from typing import Any


def _format_attrs(attrs: list[dict[str, Any]] | None, label: str) -> str:
    if not attrs:
        return f"{label}: (none)"
    lines: list[str] = [f"{label}:"]
    for attr in attrs:
        name = attr.get("name", "")
        attr_type = attr.get("type", "")
        desc = (attr.get("description") or "").strip()
        possible = attr.get("possibleValues")
        line = f"  - {name} ({attr_type})"
        if possible:
            line += f" values={possible}"
        if desc:
            line += f": {desc}"
        lines.append(line)
    return "\n".join(lines)


def _format_children_rule(value: Any) -> str:
    if value == "ALL":
        return "ALL element types allowed as children"
    if isinstance(value, list):
        if not value:
            return "no children allowed"
        return "allowed children: " + ", ".join(str(v) for v in value)
    return str(value)


def _format_binding_block(block: dict[str, Any] | None, label: str) -> str:
    if not block:
        return f"{label}: (none)"
    if not block.get("supported"):
        return f"{label}: not supported"
    parts = [f"{label}: supported"]
    for key in ("valueType", "shape", "itemShape", "label", "required", "description"):
        value = block.get(key)
        if value is not None and value != "":
            parts.append(f"  {key}: {value}")
    return "\n".join(parts)


def _format_events_block(events: dict[str, Any] | None) -> str:
    if not events:
        return "events: (none)"
    if not events.get("supported"):
        return "events: not supported"
    kinds = events.get("kinds") or []
    if kinds:
        return "events: supported kinds=" + ", ".join(str(k) for k in kinds)
    return "events: supported"


def element_to_search_text(element: dict[str, Any]) -> str:
    """Single rich text blob per elementType for embedding and keyword fallback."""
    element_type = element.get("elementType", "")
    description = (element.get("description") or "").strip()
    self_closing = element.get("selfClosing")
    children = element.get("childrenElementTypes")
    parents = element.get("parentElementTypes")
    category = element.get("category")
    implements = element.get("implementsElementType")

    parts = [
        f"elementType: {element_type}",
        f"description: {description}",
        f"selfClosing: {self_closing}",
        f"childrenElementTypes: {_format_children_rule(children)}",
    ]
    if category:
        parts.append(f"category: {category}")
    if implements:
        parts.append(f"implementsElementType: {implements}")
    if element.get("requiresFormLoaderAncestor"):
        parts.append(
            "requiresFormLoaderAncestor: true (must be inside a FormLoader subtree)"
        )
    if parents is not None:
        if isinstance(parents, list):
            parts.append(
                "parentElementTypes: "
                + (", ".join(str(p) for p in parents) if parents else "none")
            )
        else:
            parts.append(f"parentElementTypes: {parents}")

    parts.append(_format_attrs(element.get("static_attrs"), "static_attrs"))
    parts.append(_format_attrs(element.get("dynamic_attrs"), "dynamic_attrs"))
    parts.append(_format_binding_block(element.get("dataSource"), "dataSource"))
    parts.append(_format_binding_block(element.get("dataList"), "dataList"))
    parts.append(_format_events_block(element.get("events")))
    parts.append(_format_binding_block(element.get("visibility"), "visibility"))
    parts.append(_format_binding_block(element.get("enability"), "enability"))
    return "\n".join(parts)


def element_metadata(element: dict[str, Any]) -> dict[str, Any]:
    """Compact metadata returned with search hits."""
    return {
        "elementType": element.get("elementType"),
        "description": element.get("description"),
        "selfClosing": element.get("selfClosing"),
        "childrenElementTypes": element.get("childrenElementTypes"),
        "parentElementTypes": element.get("parentElementTypes"),
        "category": element.get("category"),
        "requiresFormLoaderAncestor": element.get("requiresFormLoaderAncestor"),
        "implementsElementType": element.get("implementsElementType"),
        "events_supported": (element.get("events") or {}).get("supported"),
        "event_kinds": (element.get("events") or {}).get("kinds"),
        "static_attr_names": [
            a.get("name") for a in (element.get("static_attrs") or []) if a.get("name")
        ],
        "dynamic_attr_names": [
            a.get("name") for a in (element.get("dynamic_attrs") or []) if a.get("name")
        ],
        "dataSource_supported": (element.get("dataSource") or {}).get("supported"),
        "dataList_supported": (element.get("dataList") or {}).get("supported"),
        "visibility_supported": (element.get("visibility") or {}).get("supported"),
        "enability_supported": (element.get("enability") or {}).get("supported"),
    }


def build_documents(registry: dict[str, Any]) -> list[dict[str, Any]]:
    elements = registry.get("elements") or []
    docs: list[dict[str, Any]] = []
    for element in elements:
        element_type = element.get("elementType")
        if not element_type:
            continue
        docs.append(
            {
                "elementType": element_type,
                "content": element_to_search_text(element),
                "metadata": element_metadata(element),
            }
        )
    return docs
