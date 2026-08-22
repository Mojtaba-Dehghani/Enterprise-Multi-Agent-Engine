"""Organ (composite) element templates — mirrors ui-builder *OrganJson.ts."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

_ORGAN_TEMPLATES_FILE = (
    Path(__file__).resolve().parents[1] / "data" / "organ_templates.json"
)


def load_organ_templates() -> dict[str, dict[str, Any]]:
    with open(_ORGAN_TEMPLATES_FILE, encoding="utf-8-sig") as f:
        return json.load(f)


def split_organ_entry(
    template: dict[str, Any],
) -> tuple[dict[str, Any], list[dict[str, Any]] | None, list[dict[str, Any]] | None]:
    """Return (componentElements tree, componentStates, runQueries).

    Most organ templates are a bare componentElements tree. Captcha (and similar
    system components) wrap extras alongside componentElements.
    """
    if "componentElements" in template:
        return (
            copy.deepcopy(template["componentElements"]),
            copy.deepcopy(template.get("componentStates")),
            copy.deepcopy(template.get("runQueries")),
        )
    return copy.deepcopy(template), None, None


def merge_organ_templates_into_registry(registry: dict[str, Any]) -> dict[str, Any]:
    """Attach organTemplate + hasOrganTemplate to matching registry elements."""
    templates = load_organ_templates()
    for element in registry.get("elements", []):
        element_type = element.get("elementType")
        template = templates.get(element_type)
        if template is not None:
            element["hasOrganTemplate"] = True
            element["organTemplate"] = copy.deepcopy(template)
    return registry


def registry_entry_has_organ_template(entry: dict[str, Any] | None) -> bool:
    return bool(entry and entry.get("hasOrganTemplate") and entry.get("organTemplate"))


def _parse_element_text(node: dict[str, Any]) -> dict[str, Any]:
    raw = node.get("elementText")
    if isinstance(raw, str):
        return json.loads(raw) if raw.strip() else {}
    if isinstance(raw, dict):
        return copy.deepcopy(raw)
    return {}


def _serialize_element_text(node: dict[str, Any], element_text: dict[str, Any]) -> None:
    node["elementText"] = json.dumps(element_text, ensure_ascii=False)


async def apply_root_overrides_to_organ_template(
    template: dict[str, Any],
    *,
    attrs_data: dict | None,
    style_data: dict | None,
    validation_data: dict | None,
    location: str,
    update_element_attrs_style,
) -> dict[str, Any]:
    """Deep-copy organ template and merge attrs/style/validation on the root node."""
    organ = copy.deepcopy(template)
    element_text = _parse_element_text(organ)

    if attrs_data or style_data or validation_data:
        result = await update_element_attrs_style(
            element_text,
            attrs_data,
            style_data,
            validation_data,
            location,
        )
        if not result.get("success"):
            return result

        payload = result["data"]
        if payload.get("new_attrs"):
            element_text["attrs"] = payload["new_attrs"]
        if payload.get("new_style"):
            element_text["style"] = payload["new_style"]

    _serialize_element_text(organ, element_text)
    return organ


def resolve_registry_element_with_organ(
    elements: list[dict[str, Any]], element_type: str | None
) -> dict[str, Any] | None:
    if not element_type or not str(element_type).strip():
        return None
    canonical = str(element_type).strip()
    return next((e for e in elements if e.get("elementType") == canonical), None)
