"""Tests for element registry knowledge graph."""
from __future__ import annotations

import json
import sys
from pathlib import Path

TOOLS_ROOT = Path(__file__).resolve().parents[1]
if str(TOOLS_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOLS_ROOT))

from knowledge.graph.loader import build_registry_graph
from knowledge.graph.registry import RegistryGraph
from knowledge.graph.validate import validate_element_tree
from core.placement import form_loader_requirement_error


def _graph() -> RegistryGraph:
    registry = json.loads(
        (TOOLS_ROOT / "data" / "elements_registry.json").read_text(encoding="utf-8-sig")
    )
    return build_registry_graph(registry)


def test_layout_hierarchy():
    g = _graph()
    assert g.can_place("LAYOUT_ROW", "LAYOUT")["valid"]
    assert g.can_place("LAYOUT_CELL", "LAYOUT_ROW")["valid"]
    assert g.can_place("BUTTON", "LAYOUT_CELL")["valid"]
    assert not g.can_place("LAYOUT_CELL", "LAYOUT")["valid"]
    assert not g.can_place("LAYOUT_ROW", "BUTTON")["valid"]


def test_tab_container_rules():
    g = _graph()
    assert g.can_place("TAB_ELEMENT", "TAB_CONTAINER")["valid"]
    assert not g.can_place("BUTTON", "TAB_CONTAINER")["valid"]
    assert not g.can_place("TAB_ELEMENT", None)["valid"]


def test_steper_parent():
    g = _graph()
    assert g.can_place("STEPER_ELEMENT", "STEPER_CONTAINER")["valid"]
    assert not g.can_place("STEPER_ELEMENT", "STEPPER_CONTAINER")["valid"]


def test_self_closing_cannot_have_children():
    g = _graph()
    tree = {
        "elementType": "BUTTON",
        "children": [{"elementType": "TextField"}],
    }
    result = validate_element_tree(g, tree)
    assert not result["valid"]
    assert any(e["code"] == "SELF_CLOSING_HAS_CHILDREN" for e in result["errors"])


def test_valid_layout_tree():
    g = _graph()
    tree = {
        "elementType": "LAYOUT",
        "attrs": {"container": True, "spacing": 2, "rowSpacing": 2, "xs": 12, "sm": 12, "md": 12, "lg": 12},
        "children": [
            {
                "elementType": "LAYOUT_ROW",
                "attrs": {
                    "container": True,
                    "item": True,
                    "spacing": 2,
                    "rowSpacing": 2,
                    "xs": 12,
                    "sm": 12,
                    "md": 12,
                    "lg": 12,
                },
                "children": [
                    {
                        "elementType": "LAYOUT_CELL",
                        "attrs": {"item": True, "xs": 12, "sm": 12, "md": 12, "lg": 12},
                        "children": [{"elementType": "BUTTON", "attrs": {"label": "Save"}}],
                    }
                ],
            }
        ],
    }
    result = validate_element_tree(g, tree)
    assert result["valid"], result["errors"]


def test_valid_standard_grid_tree():
    g = _graph()
    tree = {
        "elementType": "GRID_CONTAINER",
        "children": [
            {"elementType": "GRID_CONTAINER_HEADER"},
            {
                "elementType": "DATA_GRID",
                "children": [
                    {
                        "elementType": "DATA_GRID_COLUMN",
                        "children": [{"elementType": "TYPOGRAPHY"}],
                    }
                ],
            },
        ],
    }
    result = validate_element_tree(g, tree)
    assert result["valid"], result["errors"]


def test_valid_advanced_grid_with_nested_groups():
    g = _graph()
    tree = {
        "elementType": "GRID_CONTAINER",
        "children": [
            {
                "elementType": "DATA_GRID_ADVANCE",
                "children": [
                    {
                        "elementType": "DATA_GRID_ADVANCE_GROUP_COLUMN",
                        "children": [
                            {
                                "elementType": "DATA_GRID_ADVANCE_COLUMN",
                                "children": [{"elementType": "TYPOGRAPHY"}],
                            },
                            {
                                "elementType": "DATA_GRID_ADVANCE_GROUP_COLUMN",
                                "children": [
                                    {
                                        "elementType": "DATA_GRID_ADVANCE_COLUMN",
                                        "children": [{"elementType": "TYPOGRAPHY"}],
                                    },
                                    {
                                        "elementType": "DATA_GRID_ADVANCE_COLUMN",
                                        "children": [{"elementType": "TEXT_BOX"}],
                                    }
                                ],
                            },
                        ],
                    }
                ],
            }
        ],
    }
    result = validate_element_tree(g, tree)
    assert result["valid"], result["errors"]


def test_advanced_server_grid_requires_external_pagination():
    g = _graph()
    valid_tree = {
        "elementType": "GRID_CONTAINER",
        "children": [
            {
                "elementType": "DATA_GRID_ADVANCE",
                "attrs": {"dataType": "server", "pagination": False},
                "children": [{"elementType": "DATA_GRID_ADVANCE_COLUMN"}],
            },
            {
                "elementType": "PAGINATION",
                "attrs": {"paginationElement": "usersGrid"},
            },
        ],
    }
    result = validate_element_tree(g, valid_tree)
    assert result["valid"], result["errors"]

    invalid_tree = {
        "elementType": "GRID_CONTAINER",
        "children": [
            {
                "elementType": "DATA_GRID_ADVANCE",
                "attrs": {"dataType": "server", "pagination": True},
            }
        ],
    }
    result = validate_element_tree(g, invalid_tree)
    assert not result["valid"]
    assert any(
        error["code"] == "SERVER_GRID_BUILTIN_PAGINATION"
        for error in result["errors"]
    )


def test_grid_column_children_match_component_helper():
    g = _graph()
    child_types = {
        "TYPOGRAPHY",
        "BUTTON",
        "TEXT_BOX",
        "DATE_PANEL",
        "ICON_BUTTON",
        "DROP_DOWN_LIST",
        "RADIO_LIST",
        "SWITCH",
        "IMAGE_BOX",
        "FILE_VIEWER",
        "ICON",
        "TOOLTIP",
        "LOADING",
        "HYPER_LINK",
        "POPUP_CONTAINER",
        "CHECK_BOX",
        "GRID_VIEW_BUTTON",
        "GRID_DELETE_BUTTON",
        "GRID_EDIT_BUTTON",
        "GRID_ARCHIVE_BUTTON",
    }
    for column_type in ("DATA_GRID_COLUMN", "DATA_GRID_ADVANCE_COLUMN"):
        for child_type in child_types:
            placement = g.can_place(child_type, column_type)
            assert placement["valid"], (column_type, child_type, placement)

    assert (
        form_loader_requirement_error(
            "TEXT_BOX",
            form_loader_ancestor=False,
            parent_element_type="DATA_GRID_COLUMN",
        )
        is None
    )
    assert form_loader_requirement_error(
        "TEXT_BOX",
        form_loader_ancestor=False,
        parent_element_type="LAYOUT_CELL",
    )


def test_find_compatible_children_layout():
    g = _graph()
    data = g.find_compatible_children("LAYOUT")
    types = {item["elementType"] for item in data["compatible"]}
    assert types == {"LAYOUT_ROW"}


def test_unknown_type():
    g = _graph()
    assert g.get_node("NotARealType") is None
    assert not g.can_place("NotARealType", "LAYOUT")["valid"]


if __name__ == "__main__":
    test_layout_hierarchy()
    test_tab_container_rules()
    test_steper_parent()
    test_self_closing_cannot_have_children()
    test_valid_layout_tree()
    test_valid_standard_grid_tree()
    test_valid_advanced_grid_with_nested_groups()
    test_advanced_server_grid_requires_external_pagination()
    test_grid_column_children_match_component_helper()
    test_find_compatible_children_layout()
    test_unknown_type()
    print("all graph tests passed")
