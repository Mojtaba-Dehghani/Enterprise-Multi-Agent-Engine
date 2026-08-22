"""Tests for component instance graph (no upstream)."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_ROOT = Path(__file__).resolve().parents[1]
if str(TOOLS_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOLS_ROOT))

from knowledge.graph.component_graph import (
    BindingEdge,
    ComponentInstanceGraph,
    ElementNode,
    StateNode,
    _extract_bindings,
)


def test_extract_bindings_finds_state():
    attrs = {
        "label": {"type": "static", "content": "Hi"},
        "value": {"type": "componentState", "content": "state-guid-1"},
    }
    bindings = _extract_bindings("el-1", attrs)
    assert len(bindings) == 1
    assert bindings[0].binding_type == "COMPONENT_STATE"
    assert bindings[0].target_id == "state-guid-1"


def test_impact_state_usages():
    graph = ComponentInstanceGraph("comp-1")
    graph.states["state-1"] = StateNode(
        guid="state-1", english_name="isLoading", name="LOADING", state_type="BOOLEAN"
    )
    graph.elements["el-1"] = ElementNode(
        guid="el-1",
        element_type="BUTTON",
        name="Submit",
        english_name="submit",
        parent_guid=None,
        bindings=[
            BindingEdge("el-1", "disabled", "COMPONENT_STATE", "state-1", {}),
        ],
    )
    result = graph.impact_analysis("state", "state-1")
    assert result["success"]
    assert len(result["elementBindings"]) == 1
    assert result["risk"] == "high"


def test_impact_element_descendants():
    graph = ComponentInstanceGraph("comp-1")
    graph.elements["parent"] = ElementNode(
        guid="parent",
        element_type="LAYOUT_CELL",
        name=None,
        english_name=None,
        parent_guid=None,
        child_guids=["child"],
    )
    graph.elements["child"] = ElementNode(
        guid="child",
        element_type="BUTTON",
        name=None,
        english_name=None,
        parent_guid="parent",
    )
    result = graph.impact_analysis("element", "parent")
    assert result["success"]
    assert result["descendantElements"] == ["child"]


if __name__ == "__main__":
    test_extract_bindings_finds_state()
    test_impact_state_usages()
    test_impact_element_descendants()
    print("all instance graph tests passed")
