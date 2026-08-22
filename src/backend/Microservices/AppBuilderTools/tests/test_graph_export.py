"""Tests for graph export (no upstream)."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_ROOT = Path(__file__).resolve().parents[1]
if str(TOOLS_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOLS_ROOT))

from knowledge.graph.app_graph import AppInstanceGraph, CatalogComponentNode, PageNode
from knowledge.graph.component_graph import (
    ComponentInstanceGraph,
    ElementNode,
    StateNode,
)
from knowledge.graph.export import app_graph_to_mermaid, component_graph_to_mermaid


def test_component_mermaid_contains_nodes():
    graph = ComponentInstanceGraph("comp-1")
    graph.component_meta = {"englishName": "userCard"}
    graph.states["st-1"] = StateNode("st-1", "isLoading", "LOADING", "BOOLEAN")
    graph.elements["el-1"] = ElementNode(
        "el-1", "BUTTON", "Save", "saveBtn", None, []
    )
    mmd = component_graph_to_mermaid(graph, include_bindings=False, include_events=False)
    assert "flowchart TB" in mmd
    assert "Component: userCard" in mmd
    assert "BUTTON" in mmd
    assert "State: isLoading" in mmd


def test_app_mermaid_contains_catalog():
    graph = AppInstanceGraph()
    graph.pages["p1"] = PageNode("p1", "Dashboard", "dashboard", None)
    graph.components["c1"] = CatalogComponentNode("c1", "Card", "userCard", None)
    mmd = app_graph_to_mermaid(graph)
    assert "Page: dashboard" in mmd
    assert "Component: userCard" in mmd


if __name__ == "__main__":
    test_component_mermaid_contains_nodes()
    test_app_mermaid_contains_catalog()
    print("export tests passed")
