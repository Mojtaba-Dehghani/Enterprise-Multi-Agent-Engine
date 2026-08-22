"""Unit tests for upstream call-stream logging."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.upstream_call_log import (  # noqa: E402
    read_upstream_call_log,
    write_upstream_call_log,
)
import settings  # noqa: E402


def test_write_upstream_call_log_writes_pretty_json(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "UPSTREAM_CALL_LOG_ENABLED", True)
    monkeypatch.setattr(settings, "UPSTREAM_CALL_LOG_DIR", tmp_path)

    path = write_upstream_call_log(
        tool="remoteApi_list_create",
        url="https://example.test/mcp",
        headers={
            "resource-ref-id": "app-1",
            "resource-type": "app",
            "branch-id": "branch-1",
            "Cookie": "secret=value",
        },
        input_payload={"remoteApiList": [{"name": "demo"}]},
        output={"isSuccessful": True, "data": True},
        duration_ms=12.5,
        call_id="call_abc123",
    )

    assert path is not None
    assert path.exists()
    assert path.name == "call_abc123.json"
    assert path.parent == tmp_path
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["id"] == "call_abc123"
    assert len(record["calls"]) == 1
    call = record["calls"][0]
    assert call["tool"] == "remoteApi_list_create"
    assert call["headers"]["Cookie"] == "secret=value"
    assert call["input"]["remoteApiList"][0]["name"] == "demo"
    assert call["output"]["isSuccessful"] is True
    assert call["success"] is True
    assert call["durationMs"] == 12.5


def test_write_upstream_call_log_aggregates_by_id(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "UPSTREAM_CALL_LOG_ENABLED", True)
    monkeypatch.setattr(settings, "UPSTREAM_CALL_LOG_DIR", tmp_path)

    write_upstream_call_log(
        tool="first",
        url="https://example.test/mcp",
        headers={},
        input_payload={"n": 1},
        output={"ok": True},
        call_id="call_same",
    )
    write_upstream_call_log(
        tool="second",
        url="https://example.test/mcp",
        headers={},
        input_payload={"n": 2},
        output={"ok": True},
        call_id="call_same",
    )

    record = read_upstream_call_log("call_same")
    assert record is not None
    assert record["id"] == "call_same"
    assert [c["tool"] for c in record["calls"]] == ["first", "second"]


def test_write_upstream_call_log_can_be_disabled(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "UPSTREAM_CALL_LOG_ENABLED", False)
    monkeypatch.setattr(settings, "UPSTREAM_CALL_LOG_DIR", tmp_path)

    path = write_upstream_call_log(
        tool="app_list",
        url="https://example.test/mcp",
        headers={},
        input_payload={},
        output={},
        call_id="call_disabled",
    )
    assert path is None
    assert list(tmp_path.iterdir()) == []


if __name__ == "__main__":
    import tempfile

    class _Patch:
        def __init__(self):
            self._orig = {}

        def setattr(self, obj, name, value):
            self._orig[(obj, name)] = getattr(obj, name)
            setattr(obj, name, value)

        def restore(self):
            for (obj, name), value in self._orig.items():
                setattr(obj, name, value)

    with tempfile.TemporaryDirectory() as td:
        p = _Patch()
        try:
            test_write_upstream_call_log_writes_pretty_json(Path(td), p)
            test_write_upstream_call_log_aggregates_by_id(Path(td), p)
        finally:
            p.restore()
    with tempfile.TemporaryDirectory() as td:
        p = _Patch()
        try:
            test_write_upstream_call_log_can_be_disabled(Path(td), p)
        finally:
            p.restore()
    print("upstream call log tests passed")
