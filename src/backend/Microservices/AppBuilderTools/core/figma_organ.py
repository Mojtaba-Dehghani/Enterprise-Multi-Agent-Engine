"""Convert UIEngine ``figma_get`` output into ``componentOrganElement_create`` payload.

Mirrors ui-builder ``figmaModal/figmaConverter.ts``: ReactComponent tree from the
Figma convertor → ComponentElements organ tree (controlType + elementText +
setValue*/listValue* + children).
"""
from __future__ import annotations

import copy
import json
from typing import Any

import settings

# Element types that use an ICON## property as an embedded icon child / root.
_ICON_HOST_TYPES = frozenset({"BUTTON", "ICON_BUTTON", "ICON"})


def _static(content: Any) -> dict[str, Any]:
    return {"type": "static", "content": content}


def _icon_element(icons_text: str) -> dict[str, Any]:
    """Port of ui-builder ``generateIconElement`` (ICON##name$$color$$size$$hover)."""
    parts = icons_text.split("$$")
    icon_name = parts[0] if parts else ""
    icon_color = parts[1] if len(parts) > 1 else None
    icon_size = parts[2] if len(parts) > 2 else None
    hover_color = parts[3] if len(parts) > 3 else None
    icon_pack = (icon_name[:2] or "fi").lower()

    sx_content: dict[str, Any] = {}
    if icon_color is not None and icon_color != "":
        sx_content["color"] = _static(icon_color)
    if hover_color is not None and hover_color != "":
        sx_content["&:hover"] = {"color": _static(hover_color)}

    attrs: dict[str, Any] = {
        "Component": {
            "type": "import",
            "content": {
                "id": icon_name,
                "type": "package",
                "version": "latest",
                "path": f"react-icons/{icon_pack}",
                "meta": {"namedImport": True},
            },
        },
        "size": _static(icon_size or 20),
    }
    if sx_content:
        attrs["sx"] = {"type": "composition", "content": sx_content}

    return {
        "type": "element",
        "content": {
            "elementType": "KdStyledComponent",
            "selfClosing": True,
            "attrs": attrs,
            "style": {},
            "dependency": {
                "type": "package",
                "version": "latest",
                "path": "kdpa-components",
                "meta": {"namedImport": True},
            },
        },
    }


def _known_control_types(registry: dict[str, Any]) -> set[str]:
    return {
        str(e.get("elementType"))
        for e in registry.get("elements", [])
        if e.get("elementType")
    }


def _default_element_text(registry: dict[str, Any], control_type: str) -> dict[str, Any]:
    for entry in registry.get("elements", []):
        if entry.get("elementType") == control_type:
            default = entry.get("defaultElementText")
            if isinstance(default, dict):
                return copy.deepcopy(default)
            break
    # Minimal fallback when registry has no default (should be rare).
    return {
        "elementType": control_type,
        "style": {},
        "attrs": {},
        "dependency": {
            "type": "package",
            "version": "latest",
            "path": "kdpa-components",
            "meta": {"namedImport": True},
        },
    }


def _find_asset(
    assets: list[dict[str, Any]], name: str | None
) -> tuple[dict[str, Any] | None, int]:
    if not name:
        return None, -1
    for index, asset in enumerate(assets):
        if asset.get("name") == name:
            return asset, index
    return None, -1


def convert_react_component(
    item: dict[str, Any],
    assets: list[dict[str, Any]],
    registry: dict[str, Any],
    known_types: set[str],
) -> dict[str, Any] | None:
    """Convert one Figma convertor ReactComponent to a ComponentElements node."""
    control_type = str(item.get("type") or "").strip()
    if control_type not in known_types:
        return None

    properties = item.get("properties") if isinstance(item.get("properties"), dict) else {}
    styles = item.get("styles") if isinstance(item.get("styles"), dict) else {}

    attrs: dict[str, Any] = {}
    for key, value in properties.items():
        if isinstance(value, str) and value.startswith("ICON##"):
            attrs[key] = _icon_element(value.split("ICON##", 1)[1])
        else:
            attrs[key] = _static(value)

    icon_element: dict[str, Any] | None = None
    if control_type in _ICON_HOST_TYPES and "icon" in attrs:
        icon_element = attrs.pop("icon")

    style = {key: _static(value) for key, value in styles.items()}

    inner_children: list[dict[str, Any]] = []
    if control_type == "BUTTON":
        children_text = properties.get("children")
        if children_text is not None:
            inner_children.append(_static(children_text))
        if icon_element is not None:
            inner_children.append(icon_element)
    elif control_type == "ICON_BUTTON" and icon_element is not None:
        inner_children.append(icon_element)

    element = _default_element_text(registry, control_type)
    base_attrs = element.get("attrs") if isinstance(element.get("attrs"), dict) else {}
    if "Component" in base_attrs:
        element["attrs"] = {**base_attrs, **attrs}
    else:
        element["attrs"] = attrs
    element["style"] = {**(element.get("style") or {}), **style}
    if inner_children:
        element["innerChildren"] = inner_children

    if control_type == "ICON" and icon_element is not None:
        content = icon_element.get("content")
        if isinstance(content, dict):
            element = {
                **content,
                "attrs": {
                    **attrs,
                    **(content.get("attrs") or {}),
                },
                "style": {
                    **style,
                    **(content.get("style") or {}),
                },
                "innerChildren": [],
            }

    result: dict[str, Any] = {
        "controlType": control_type,
        "elementText": "",
        "elementType": "PUBLIC",
    }

    if control_type == "RADIO_LIST" and "options" in attrs:
        options_content = (attrs["options"] or {}).get("content")
        options_list = options_content if isinstance(options_content, list) else []
        result["listValueModel"] = "CONSTANT"
        result["listValueConstant"] = json.dumps(
            [
                {"label": (opt or {}).get("label"), "id": str(index)}
                for index, opt in enumerate(options_list)
                if isinstance(opt, dict)
            ],
            ensure_ascii=False,
        )
    elif control_type == "IMAGE_BOX":
        src = attrs.get("src")
        src_name = src.get("content") if isinstance(src, dict) else None
        asset, asset_key = _find_asset(assets, src_name if isinstance(src_name, str) else None)
        if asset is not None:
            result["setValueModel"] = "CONSTANT"
            result["setValueText"] = asset.get("data")
            result["assetKey"] = asset_key
        if isinstance(element.get("attrs"), dict):
            element["attrs"].pop("src", None)
    elif control_type == "ACCORDION":
        label = attrs.get("label")
        if isinstance(label, dict) and label.get("content") is not None:
            result["setValueModel"] = "CONSTANT"
            result["setValueText"] = label.get("content")
        if isinstance(element.get("attrs"), dict):
            element["attrs"].pop("label", None)
    elif control_type == "TYPOGRAPHY":
        children = attrs.get("children")
        if isinstance(children, dict) and children.get("content") is not None:
            result["setValueModel"] = "CONSTANT"
            result["setValueText"] = children.get("content")
        if isinstance(element.get("attrs"), dict):
            element["attrs"].pop("children", None)

    children_out: list[dict[str, Any]] = []
    for child in item.get("children") or []:
        if not isinstance(child, dict):
            continue
        converted = convert_react_component(child, assets, registry, known_types)
        if converted is not None:
            children_out.append(converted)
    if children_out:
        result["children"] = children_out

    result["elementText"] = json.dumps(element, ensure_ascii=False)
    if item.get("nodeId") is not None:
        result["nodeId"] = item.get("nodeId")
    if item.get("componentNodeId") is not None:
        result["componentNodeId"] = item.get("componentNodeId")
    return result


def figma_ui_body_to_organ(
    figma_body: dict[str, Any],
    *,
    registry: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build organ create inputs from a parsed ``figmaUIBody`` object.

    Returns:
      {
        "componentElements": <DIV wrapper with children>,
        "assets": [{"key", "data", "englishName"}, ...],
        "validationResult": {...} | None,
        "components": [...],
      }

    Raises:
      ValueError when validation failed or no convertible elements exist.
    """
    validation = figma_body.get("validationResult")
    if isinstance(validation, dict) and validation.get("isValid") is False:
        errors = validation.get("errors") or []
        messages = [
            e.get("message") if isinstance(e, dict) else str(e) for e in errors
        ]
        detail = "; ".join(m for m in messages if m) or "Figma convertor validation failed"
        raise ValueError(detail)

    reg = registry if registry is not None else settings.load_elements_registry()
    known = _known_control_types(reg)
    assets_list = [
        a for a in (figma_body.get("figmaAssetsList") or []) if isinstance(a, dict)
    ]

    children: list[dict[str, Any]] = []
    for item in figma_body.get("elements") or []:
        if not isinstance(item, dict):
            continue
        converted = convert_react_component(item, assets_list, reg, known)
        if converted is not None:
            children.append(converted)

    if not children:
        raise ValueError(
            "No convertible AppBuilder elements in figmaUIBody "
            "(unknown control types or empty elements list)."
        )

    div_default = _default_element_text(reg, "DIV")
    div_default["style"] = {}
    component_elements: dict[str, Any] = {
        "controlType": "DIV",
        "elementType": "PUBLIC",
        "elementText": json.dumps(div_default, ensure_ascii=False),
        "children": children,
    }

    organ_assets = [
        {
            "key": index,
            "data": asset.get("data"),
            "englishName": asset.get("name"),
        }
        for index, asset in enumerate(assets_list)
    ]

    return {
        "componentElements": component_elements,
        "assets": organ_assets,
        "validationResult": validation if isinstance(validation, dict) else None,
        "components": figma_body.get("components") or [],
    }
