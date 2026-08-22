"""TTL cache for per-session dynamic knowledge graphs."""
from __future__ import annotations

import time
from typing import Generic, TypeVar

from core.request_headers import incoming_mcp_headers
from knowledge import config as rag

T = TypeVar("T")


class GraphCache(Generic[T]):
    def __init__(self, ttl_seconds: int | None = None) -> None:
        self._ttl = ttl_seconds if ttl_seconds is not None else rag.GRAPH_CACHE_TTL
        self._entries: dict[str, tuple[float, T]] = {}

    @staticmethod
    def scope_key(scope: str, entity_id: str) -> str:
        headers = incoming_mcp_headers()
        resource = headers.get("resource-ref-id", "")
        branch = headers.get("branch-id", "")
        return f"{scope}|{entity_id}|{resource}|{branch}"

    def get(self, key: str) -> T | None:
        entry = self._entries.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if time.monotonic() > expires_at:
            del self._entries[key]
            return None
        return value

    def set(self, key: str, value: T) -> None:
        self._entries[key] = (time.monotonic() + self._ttl, value)

    def invalidate(self, key: str) -> None:
        self._entries.pop(key, None)

    def clear(self) -> None:
        self._entries.clear()
