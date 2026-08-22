"""Validate Tree JSON plans against the element registry knowledge graph."""
from __future__ import annotations

from typing import Any

from knowledge.graph.registry import RegistryGraph


_GRID_CELL_PARENT_TYPES = frozenset({"DATA_GRID_COLUMN", "DATA_GRID_ADVANCE_COLUMN"})


def _node_type(raw: dict[str, Any]) -> str | None:
    value = raw.get("elementType") or raw.get("controlType")
    if value is None:
        return None
    return str(value)


def _node_attrs(raw: dict[str, Any]) -> dict[str, Any]:
    attrs = raw.get("attrs")
    return attrs if isinstance(attrs, dict) else {}


def _attr_value(value: Any) -> Any:
    """Return a plain value from either Tree JSON or a stored KDL attr."""
    if isinstance(value, dict) and "content" in value:
        return value["content"]
    return value


def _node_children(raw: dict[str, Any]) -> list[Any]:
    children = raw.get("children")
    return children if isinstance(children, list) else []


def validate_element_tree(
    graph: RegistryGraph,
    tree: Any,
    *,
    parent_element_type: str | None = None,
    path: str = "root",
    check_attributes: bool = True,
) -> dict[str, Any]:
    """Validate orchestrator Tree JSON against registry parent/child and attr rules.

    Also enforces FormLoader-ancestor for FORM fields and Layout grid hierarchy
    via `can_place` (Layout → LayoutRow → LayoutCell).
    Prefer ``check_attributes=True`` for form plans (unknown attrs become warnings).
    """
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    nodes_checked = 0

    def add_error(node_path: str, code: str, message: str) -> None:
        errors.append({"path": node_path, "code": code, "message": message})

    def add_warning(node_path: str, code: str, message: str) -> None:
        warnings.append({"path": node_path, "code": code, "message": message})

    def _layout_row_span_warning(node: dict[str, Any], node_path: str) -> None:
        """Warn when LayoutCell xs values in a LayoutRow do not sum to 12."""
        children = _node_children(node)
        xs_values: list[int] = []
        for child in children:
            if not isinstance(child, dict):
                continue
            child_type = _node_type(child) or ""
            if child_type not in {"LAYOUT_CELL", "LAYOUT_CELL"}:
                continue
            attrs = _node_attrs(child)
            xs = attrs.get("xs")
            if isinstance(xs, bool) or not isinstance(xs, (int, float)):
                continue
            xs_values.append(int(xs))
        if len(xs_values) >= 2 and sum(xs_values) != 12:
            add_warning(
                node_path,
                "LAYOUT_ROW_SPAN",
                (
                    f"LayoutCell xs values in this row sum to {sum(xs_values)}, "
                    "expected 12 (see /skills/layout-grid/SKILL.md)"
                ),
            )

    def walk(
        node: Any,
        parent_type: str | None,
        node_path: str,
        *,
        form_loader_ancestor: bool,
    ) -> None:
        nonlocal nodes_checked
        if not isinstance(node, dict):
            add_error(node_path, "INVALID_NODE", "Each tree node must be a JSON object")
            return

        nodes_checked += 1
        raw_type = _node_type(node)
        if not raw_type:
            add_error(node_path, "MISSING_ELEMENT_TYPE", "Node is missing elementType")
            return

        placement = graph.can_place(raw_type, parent_type)
        if not placement["valid"]:
            add_error(node_path, "INVALID_PLACEMENT", placement["reason"])
            return

        canonical_type = placement["childElementType"]
        registry_node = graph.get_node(canonical_type)
        if registry_node is None:
            add_error(node_path, "UNKNOWN_TYPE", f"Unknown elementType: {raw_type}")
            return

        if (
            registry_node.requires_form_loader_ancestor
            and not form_loader_ancestor
            and parent_type not in _GRID_CELL_PARENT_TYPES
        ):
            add_error(
                node_path,
                "FORM_REQUIRES_FORM_LOADER",
                (
                    f"{canonical_type} has category FORM and must be placed inside a "
                    "FormLoader subtree (FormLoader → layout → fields). "
                    "Start every form with a FormLoader root. "
                    "Load /skills/form-building/SKILL.md."
                ),
            )

        children = _node_children(node)
        if registry_node.self_closing and children:
            add_error(
                node_path,
                "SELF_CLOSING_HAS_CHILDREN",
                f"{canonical_type} is selfClosing and cannot have children",
            )

        if canonical_type == "LAYOUT_ROW":
            _layout_row_span_warning(node, node_path)

        if canonical_type == "DATA_GRID_ADVANCE":
            grid_attrs = _node_attrs(node)
            if (
                _attr_value(grid_attrs.get("dataType")) == "server"
                and _attr_value(grid_attrs.get("pagination")) is True
            ):
                add_error(
                    node_path,
                    "SERVER_GRID_BUILTIN_PAGINATION",
                    (
                        "DataGridAdvance with dataType='server' must set pagination=false. "
                        "For server paging, add a sibling Pagination under the same "
                        "GridContainer and set its paginationElement to the grid englishName."
                    ),
                )

        if check_attributes:
            attrs = _node_attrs(node)
            static_names = registry_node.static_attr_names()
            dynamic_names = registry_node.dynamic_attr_names()
            allowed = static_names | dynamic_names
            for key in attrs:
                if key in {"rules", "validation"}:
                    continue
                if key not in allowed:
                    add_warning(
                        node_path,
                        "UNKNOWN_ATTR",
                        (
                            f"Attribute '{key}' is not in registry static_attrs/dynamic_attrs "
                            f"for {canonical_type}"
                        ),
                    )
                elif key in dynamic_names:
                    add_warning(
                        node_path,
                        "DYNAMIC_ATTR_IN_TREE",
                        (
                            f"Attribute '{key}' is dynamic — set via "
                            f"connect_element_dynamic_attr_* tools, not attrs on create"
                        ),
                    )

        for index, child in enumerate(children):
            child_path = f"{node_path}.children[{index}]"
            walk(
                child,
                canonical_type,
                child_path,
                form_loader_ancestor=(
                    form_loader_ancestor or canonical_type == "FORM_LOADER"
                ),
            )

    if tree is None:
        add_error(path, "EMPTY_TREE", "Tree is null")
    elif isinstance(tree, list):
        for index, item in enumerate(tree):
            walk(item, parent_element_type, f"{path}[{index}]", form_loader_ancestor=False)
    else:
        walk(tree, parent_element_type, path, form_loader_ancestor=False)

    return {
        "valid": len(errors) == 0,
        "nodesChecked": nodes_checked,
        "errorCount": len(errors),
        "warningCount": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }
