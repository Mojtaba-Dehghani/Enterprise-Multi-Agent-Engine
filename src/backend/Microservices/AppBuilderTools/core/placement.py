"""Hard parent/child placement checks for element create/paste/move.

Uses the registry knowledge graph (`can_place`) plus FormLoader-ancestor rules.
Call before any upstream write that attaches a child under a parent.
"""
from __future__ import annotations

from typing import Any, Callable, Awaitable


_GRID_CELL_PARENT_TYPES = frozenset({"DATA_GRID_COLUMN", "DATA_GRID_ADVANCE_COLUMN"})


def normalize_parent_type(control_type: str | None) -> str | None:
    """Treat designer root (`None` / empty) as no parent for placement rules."""
    if control_type is None:
        return None
    text = str(control_type).strip()
    if not text or text.lower() in {"none", "null"}:
        return None
    return text


def placement_error(
    child_element_type: str,
    parent_element_type: str | None,
) -> str | None:
    """Return an error message if child cannot be placed under parent, else None."""
    from knowledge.graph.registry import get_registry_graph

    parent = normalize_parent_type(parent_element_type)
    result = get_registry_graph().can_place(child_element_type, parent)
    if result["valid"]:
        return None
    return (
        f"Invalid parent/child placement: {result['reason']}. "
        "Load /skills/element-registry and /skills/layout-grid; "
        "run can_place_element / validate_element_tree_plan before create."
    )


def form_loader_requirement_error(
    child_element_type: str,
    *,
    form_loader_ancestor: bool,
    parent_element_type: str | None = None,
) -> str | None:
    """Return an error if FORM field is outside FormLoader or a grid cell."""
    from knowledge.graph.registry import get_registry_graph

    canonical = (child_element_type or "").strip() or child_element_type
    canonical_parent = (
        (parent_element_type or "").strip() or parent_element_type
        if parent_element_type
        else None
    )
    node = get_registry_graph().get_node(canonical)
    if node is None:
        return None
    if (
        node.requires_form_loader_ancestor
        and not form_loader_ancestor
        and canonical_parent not in _GRID_CELL_PARENT_TYPES
    ):
        return (
            f"{canonical} requires a FormLoader ancestor "
            "(FORM_LOADER → LAYOUT → LAYOUT_ROW → LAYOUT_CELL → fields). "
            "Load /skills/form-building/SKILL.md and place FORM fields under FORM_LOADER."
        )
    return None


def is_form_loader_type(control_type: str | None) -> bool:
    canonical = (control_type or "").strip() if control_type else None
    return canonical == "FORM_LOADER"


async def has_form_loader_ancestor(
    parent_element_id: str,
    *,
    fetch_element: Callable[[str], Awaitable[dict[str, Any]]],
    max_depth: int = 64,
) -> bool:
    """Walk parent chain starting at `parent_element_id` (inclusive)."""
    current: str | None = parent_element_id
    seen: set[str] = set()
    for _ in range(max_depth):
        if not current or current in seen:
            break
        seen.add(current)
        data = await fetch_element(current)
        info = data.get("info") or {}
        if is_form_loader_type(info.get("controlType")):
            return True
        current = data.get("parent") or info.get("parentElementId")
    return False


async def validate_create_placement(
    *,
    child_element_type: str,
    parent_element_type: str | None,
    parent_element_id: str,
    form_loader_ancestor: bool | None = None,
    fetch_element: Callable[[str], Awaitable[dict[str, Any]]] | None = None,
) -> str | None:
    """Validate registry placement + optional FormLoader ancestor for one create."""
    err = placement_error(child_element_type, parent_element_type)
    if err:
        return err

    ancestor = form_loader_ancestor
    if ancestor is None:
        if is_form_loader_type(parent_element_type):
            ancestor = True
        elif fetch_element is not None:
            ancestor = await has_form_loader_ancestor(
                parent_element_id, fetch_element=fetch_element
            )
        else:
            ancestor = False

    return form_loader_requirement_error(
        child_element_type,
        form_loader_ancestor=bool(ancestor),
        parent_element_type=parent_element_type,
    )
