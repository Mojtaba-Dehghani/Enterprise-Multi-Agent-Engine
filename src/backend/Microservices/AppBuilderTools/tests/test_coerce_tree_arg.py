"""Unit tests for validate_element_tree_plan tree coercion."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from servers.knowledge import _coerce_tree_arg  # noqa: E402


def test_coerce_native_dict():
    tree = {"elementType": "GRID_CONTAINER", "children": []}
    assert _coerce_tree_arg(tree) is tree


def test_coerce_native_list():
    tree = [{"elementType": "GRID_CONTAINER"}]
    assert _coerce_tree_arg(tree) is tree


def test_coerce_json_string_object():
    raw = '{"elementType": "GRID_CONTAINER", "children": []}'
    assert _coerce_tree_arg(raw) == {
        "elementType": "GRID_CONTAINER",
        "children": [],
    }


def test_coerce_json_string_array():
    raw = json.dumps(
        [
            {
                "elementType": "GRID_CONTAINER",
                "children": [
                    {
                        "elementType": "DATA_GRID_ADVANCE",
                        "children": [
                            {
                                "elementType": "DATA_GRID_ADVANCE_COLUMN",
                                "children": [{"elementType": "TYPOGRAPHY"}],
                            }
                        ],
                    }
                ],
            }
        ]
    )
    parsed = _coerce_tree_arg(raw)
    assert isinstance(parsed, list)
    assert parsed[0]["elementType"] == "GRID_CONTAINER"


def test_coerce_rejects_json_primitive():
    try:
        _coerce_tree_arg('"just a string"')
        raise AssertionError("expected TypeError")
    except TypeError as exc:
        assert "object or array" in str(exc)


def test_coerce_rejects_invalid_json():
    try:
        _coerce_tree_arg("{not-json")
        raise AssertionError("expected JSONDecodeError")
    except json.JSONDecodeError:
        pass


if __name__ == "__main__":
    test_coerce_native_dict()
    test_coerce_native_list()
    test_coerce_json_string_object()
    test_coerce_json_string_array()
    test_coerce_rejects_json_primitive()
    test_coerce_rejects_invalid_json()
    print("all coerce_tree_arg tests passed")
