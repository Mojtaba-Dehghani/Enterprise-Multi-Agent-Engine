"""Extract structured plan artifacts from assistant text (plan+json fence)."""
from __future__ import annotations

import json
import re
from typing import Any

from core.behavior_mode import PLAN_JSON_FENCE_START

_FENCE_RE = re.compile(
    r"```plan\+json\s*([\s\S]*?)```",
    re.IGNORECASE,
)


def _as_str_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if item is not None and str(item).strip() != ""]


def _normalize_todo(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    content = str(raw.get("content") or "").strip()
    if not content and not str(raw.get("id") or "").strip():
        return None
    todo: dict[str, Any] = {
        "id": str(raw.get("id") or "").strip() or None,
        "content": content,
        "status": str(raw.get("status") or "pending").strip() or "pending",
    }
    if "action" in raw and raw.get("action") is not None:
        todo["action"] = str(raw.get("action") or "").strip()
    depends = raw.get("depends_on")
    if isinstance(depends, list):
        todo["depends_on"] = [str(d) for d in depends]
    if "acceptance" in raw and raw.get("acceptance") is not None:
        todo["acceptance"] = str(raw.get("acceptance") or "").strip()
    # Drop None id for cleaner SSE when missing
    if todo["id"] is None:
        del todo["id"]
    return todo


def _normalize_todos(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    out: list[dict[str, Any]] = []
    for item in value:
        todo = _normalize_todo(item)
        if todo is not None:
            out.append(todo)
    return out


def _normalize_phases(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    phases: list[dict[str, Any]] = []
    for raw in value:
        if not isinstance(raw, dict):
            continue
        phase = {
            "id": str(raw.get("id") or "").strip(),
            "name": str(raw.get("name") or "").strip(),
            "domain": str(raw.get("domain") or "unknown").strip() or "unknown",
            "todos": _normalize_todos(raw.get("todos")),
        }
        phases.append(phase)
    return phases


def _normalize_bindings(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    bindings: list[dict[str, Any]] = []
    for raw in value:
        if not isinstance(raw, dict):
            continue
        bindings.append(
            {
                "element": str(raw.get("element") or "").strip(),
                "service": str(raw.get("service") or "").strip(),
                "field": str(raw.get("field") or "").strip(),
                "notes": str(raw.get("notes") or "").strip(),
            }
        )
    return bindings


def _flatten_phase_todos(phases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    flat: list[dict[str, Any]] = []
    for phase in phases:
        for todo in phase.get("todos") or []:
            if isinstance(todo, dict):
                flat.append(dict(todo))
    return flat


def extract_plan_artifact(text: str) -> dict[str, Any] | None:
    """Parse the first ```plan+json ... ``` block into an SSE-ready payload fragment.

    Supports schema v1 (title/markdown/todos/risks) and v2 (phases, bindings, …).
    When phases exist and top-level todos are empty, todos are flattened from phases.
    """
    _ = PLAN_JSON_FENCE_START  # marker documented for importers / docs
    match = _FENCE_RE.search(text or "")
    if not match:
        return None
    raw = match.group(1).strip()
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {
            "version": 1,
            "title": "",
            "markdown": raw,
            "goal": "",
            "assumptions": [],
            "phases": [],
            "bindings": [],
            "todos": [],
            "risks": [],
            "open_questions": [],
        }
    if not isinstance(data, dict):
        return {
            "version": 1,
            "title": "",
            "markdown": str(data),
            "goal": "",
            "assumptions": [],
            "phases": [],
            "bindings": [],
            "todos": [],
            "risks": [],
            "open_questions": [],
        }

    title = str(data.get("title") or "").strip()
    # Never fall back to raw JSON — that duplicates the plan card as a code dump in UI.
    markdown = str(data.get("markdown") or "").strip()
    goal = str(data.get("goal") or "").strip()
    assumptions = _as_str_list(data.get("assumptions"))
    phases = _normalize_phases(data.get("phases"))
    bindings = _normalize_bindings(data.get("bindings"))
    todos = _normalize_todos(data.get("todos"))
    if not todos and phases:
        todos = _flatten_phase_todos(phases)
    risks = _as_str_list(data.get("risks"))
    open_questions = _as_str_list(data.get("open_questions"))

    version_raw = data.get("version")
    try:
        version = int(version_raw) if version_raw is not None else (2 if phases else 1)
    except (TypeError, ValueError):
        version = 2 if phases else 1

    return {
        "version": version,
        "title": title,
        "markdown": markdown,
        "goal": goal,
        "assumptions": assumptions,
        "phases": phases,
        "bindings": bindings,
        "todos": todos,
        "risks": risks,
        "open_questions": open_questions,
    }


def strip_plan_fence(text: str) -> str:
    """Remove plan+json fence from chat text so the UI shows only prose + plan card."""
    cleaned = _FENCE_RE.sub("", text or "")
    # Collapse leftover blank runs from where the fence sat.
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()
