"""In-memory knowledge graph for app catalog (pages, layouts, components)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from knowledge.graph import upstream as up


@dataclass
class PageNode:
    guid: str
    name: str | None
    english_name: str | None
    description: str | None


@dataclass
class LayoutNode:
    guid: str
    name: str | None
    english_name: str | None
    description: str | None


@dataclass
class CatalogComponentNode:
    guid: str
    name: str | None
    english_name: str | None
    description: str | None


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


class AppInstanceGraph:
    """Dynamic KG for app-level catalog."""

    def __init__(self) -> None:
        self.synced_at: str | None = None
        self.pages: dict[str, PageNode] = {}
        self.layouts: dict[str, LayoutNode] = {}
        self.components: dict[str, CatalogComponentNode] = {}

    def status(self) -> dict[str, Any]:
        return {
            "syncedAt": self.synced_at,
            "pageCount": len(self.pages),
            "layoutCount": len(self.layouts),
            "componentCount": len(self.components),
        }

    async def sync(self) -> dict[str, Any]:
        self.pages.clear()
        self.layouts.clear()
        self.components.clear()

        for raw in await up.fetch_pages():
            guid = str(raw.get("guid") or "")
            if not guid:
                continue
            self.pages[guid] = PageNode(
                guid=guid,
                name=raw.get("name"),
                english_name=raw.get("englishName"),
                description=raw.get("description"),
            )

        for raw in await up.fetch_layouts():
            guid = str(raw.get("guid") or "")
            if not guid:
                continue
            self.layouts[guid] = LayoutNode(
                guid=guid,
                name=raw.get("name"),
                english_name=raw.get("englishName"),
                description=raw.get("description"),
            )

        for raw in await up.fetch_components():
            guid = str(raw.get("guid") or "")
            if not guid:
                continue
            self.components[guid] = CatalogComponentNode(
                guid=guid,
                name=raw.get("name"),
                english_name=raw.get("englishName"),
                description=raw.get("description"),
            )

        self.synced_at = _utc_now()
        return self.status()

    def summary(self) -> dict[str, Any]:
        return {
            "counts": self.status(),
            "pages": [
                {
                    "guid": p.guid,
                    "name": p.name,
                    "englishName": p.english_name,
                }
                for p in self.pages.values()
            ],
            "layouts": [
                {
                    "guid": l.guid,
                    "name": l.name,
                    "englishName": l.english_name,
                }
                for l in self.layouts.values()
            ],
            "components": [
                {
                    "guid": c.guid,
                    "name": c.name,
                    "englishName": c.english_name,
                }
                for c in self.components.values()
            ],
        }

    def find_components(self, search_text: str | None = None) -> list[dict[str, Any]]:
        needle = (search_text or "").strip().casefold()
        results: list[dict[str, Any]] = []
        for comp in self.components.values():
            if needle:
                hay = " ".join(
                    filter(None, [comp.name, comp.english_name, comp.guid, comp.description])
                ).casefold()
                if needle not in hay:
                    continue
            results.append(
                {
                    "guid": comp.guid,
                    "name": comp.name,
                    "englishName": comp.english_name,
                    "description": comp.description,
                }
            )
        return results

    def find_pages(self, search_text: str | None = None) -> list[dict[str, Any]]:
        needle = (search_text or "").strip().casefold()
        results: list[dict[str, Any]] = []
        for page in self.pages.values():
            if needle:
                hay = " ".join(
                    filter(None, [page.name, page.english_name, page.guid, page.description])
                ).casefold()
                if needle not in hay:
                    continue
            results.append(
                {
                    "guid": page.guid,
                    "name": page.name,
                    "englishName": page.english_name,
                }
            )
        return results

    def impact_delete_component(self, component_guid: str) -> dict[str, Any]:
        if component_guid not in self.components:
            return {"success": False, "error": f"Unknown component: {component_guid}"}
        comp = self.components[component_guid]
        return {
            "success": True,
            "targetType": "component",
            "targetGuid": component_guid,
            "englishName": comp.english_name,
            "risk": "high",
            "message": (
                "Deleting a catalog component removes its element tree, states, "
                "properties, and events. Sync component graph for detailed impact."
            ),
            "recommendation": (
                f"Call sync_component_graph('{component_guid}') then "
                "impact_analysis(target_type='element', ...) on root elements."
            ),
        }

    def export_json(self) -> dict[str, Any]:
        from knowledge.graph.export import app_graph_to_json

        return app_graph_to_json(self)

    def export_mermaid(self) -> str:
        from knowledge.graph.export import app_graph_to_mermaid

        return app_graph_to_mermaid(self)
