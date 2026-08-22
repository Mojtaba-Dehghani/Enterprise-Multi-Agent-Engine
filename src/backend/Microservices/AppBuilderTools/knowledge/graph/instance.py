"""Accessors for cached dynamic knowledge graphs."""
from __future__ import annotations

from knowledge.graph.app_graph import AppInstanceGraph
from knowledge.graph.cache import GraphCache
from knowledge.graph.component_graph import ComponentInstanceGraph

_component_cache: GraphCache[ComponentInstanceGraph] = GraphCache()
_app_cache: GraphCache[AppInstanceGraph] = GraphCache()
_APP_SCOPE = "app"
_COMPONENT_SCOPE = "component"


async def get_component_graph(
    component_id: str,
    *,
    force: bool = False,
    include_events: bool = True,
) -> ComponentInstanceGraph:
    key = GraphCache.scope_key(_COMPONENT_SCOPE, component_id)
    if not force:
        cached = _component_cache.get(key)
        if cached is not None:
            return cached

    graph = ComponentInstanceGraph(component_id)
    await graph.sync(include_events=include_events)
    _component_cache.set(key, graph)
    return graph


async def get_app_graph(*, force: bool = False) -> AppInstanceGraph:
    key = GraphCache.scope_key(_APP_SCOPE, "catalog")
    if not force:
        cached = _app_cache.get(key)
        if cached is not None:
            return cached

    graph = AppInstanceGraph()
    await graph.sync()
    _app_cache.set(key, graph)
    return graph


def invalidate_component_graph(component_id: str) -> None:
    key = GraphCache.scope_key(_COMPONENT_SCOPE, component_id)
    _component_cache.invalidate(key)


def invalidate_app_graph() -> None:
    key = GraphCache.scope_key(_APP_SCOPE, "catalog")
    _app_cache.invalidate(key)
