"""Shared Agent / Plan / Ask behavior-mode contract for AiEngine."""
from __future__ import annotations

from typing import Literal

BehaviorMode = Literal["agent", "plan", "ask"]

BEHAVIOR_MODES: frozenset[str] = frozenset({"agent", "plan", "ask"})
DEFAULT_BEHAVIOR_MODE: BehaviorMode = "agent"

# Fence used in plan_mode prompt + SSE artifact extraction.
PLAN_JSON_FENCE_START = "```plan+json"
PLAN_JSON_FENCE_END = "```"


def normalize_behavior_mode(value: str | None) -> BehaviorMode:
    mode = (value or DEFAULT_BEHAVIOR_MODE).strip().lower()
    if mode not in BEHAVIOR_MODES:
        return DEFAULT_BEHAVIOR_MODE
    return mode  # type: ignore[return-value]


def allows_mutations(mode: str | None) -> bool:
    """True only in agent mode — enables mutation MCP tools and Executor subagents."""
    return normalize_behavior_mode(mode) == "agent"


# Alias: use only when gating Executor registration (prefer allows_mutations at call sites).
allows_subagents = allows_mutations


def agent_cache_key(llm_cache_key: str, behavior_mode: str | None) -> str:
    return f"{llm_cache_key}\0{normalize_behavior_mode(behavior_mode)}"
