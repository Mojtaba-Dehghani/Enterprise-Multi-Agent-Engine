"""Shared payload helpers for WorkDesigner MCP wrappers."""
from __future__ import annotations

from typing import Any


def omit_none(**fields: Any) -> dict[str, Any]:
    return {key: value for key, value in fields.items() if value is not None}
