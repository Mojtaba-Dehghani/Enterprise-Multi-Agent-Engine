"""Persist full upstream MCP call traces (input / headers / output).

Writes one pretty JSON file per tool call id under::

    logs/upstream/{tool_call_id}.json

Multiple upstream calls for the same id are aggregated into ``calls[]``.
Logging failures must never break the upstream call itself.
"""
from __future__ import annotations

import json
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import settings

_SAFE_ID_RE = re.compile(r"[^\w\-]+")


def _enabled() -> bool:
    return bool(getattr(settings, "UPSTREAM_CALL_LOG_ENABLED", True))


def _log_dir() -> Path:
    configured = getattr(settings, "UPSTREAM_CALL_LOG_DIR", None)
    if configured:
        return Path(configured)
    return settings.PROJECT_ROOT / "logs" / "upstream"


def _json_safe(value: Any) -> Any:
    try:
        json.dumps(value, ensure_ascii=False, default=str)
        return value
    except TypeError:
        return str(value)


def safe_call_id(call_id: str | None) -> str:
    raw = (call_id or "").strip() or str(uuid.uuid4())
    safe = _SAFE_ID_RE.sub("_", raw)[:200].strip("_")
    return safe or str(uuid.uuid4())


def write_upstream_call_log(
    *,
    tool: str | None,
    url: str | None,
    headers: dict[str, str] | None,
    input_payload: Any,
    output: Any = None,
    error: str | None = None,
    duration_ms: float | None = None,
    call_id: str | None = None,
) -> Path | None:
    """Write/append one pretty JSON file for the call. Returns the log path."""
    if not _enabled():
        return None

    try:
        now = datetime.now(timezone.utc)
        log_dir = _log_dir()
        log_dir.mkdir(parents=True, exist_ok=True)

        log_id = safe_call_id(call_id)
        log_path = log_dir / f"{log_id}.json"

        entry = {
            "ts": now.isoformat(),
            "tool": tool,
            "url": url,
            "durationMs": duration_ms,
            "success": error is None,
            "error": error,
            "headers": dict(headers or {}),
            "input": _json_safe(input_payload),
            "output": _json_safe(output),
        }

        calls: list[dict[str, Any]] = []
        if log_path.is_file():
            try:
                existing = json.loads(log_path.read_text(encoding="utf-8"))
                if isinstance(existing, dict):
                    prior = existing.get("calls")
                    if isinstance(prior, list):
                        calls = [c for c in prior if isinstance(c, dict)]
            except (OSError, json.JSONDecodeError, TypeError):
                calls = []

        calls.append(entry)
        record = {
            "id": log_id,
            "updatedAt": now.isoformat(),
            "calls": calls,
        }
        log_path.write_text(
            json.dumps(record, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        return log_path
    except Exception:
        # Never let logging break upstream calls.
        return None


def read_upstream_call_log(call_id: str) -> dict[str, Any] | None:
    """Return the aggregated log JSON for *call_id*, or None if missing."""
    safe = safe_call_id(call_id)
    log_dir = _log_dir().resolve()
    path = (log_dir / f"{safe}.json").resolve()
    try:
        path.relative_to(log_dir)
    except ValueError:
        return None
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, TypeError):
        return None
    return data if isinstance(data, dict) else None


class UpstreamCallTimer:
    """Simple wall-clock helper for call duration."""

    def __init__(self) -> None:
        self._start = time.perf_counter()

    def ms(self) -> float:
        return round((time.perf_counter() - self._start) * 1000, 2)
