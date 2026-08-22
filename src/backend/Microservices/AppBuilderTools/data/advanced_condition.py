"""Advanced condition — product contract (JsonLogic + Condition fields)."""

from __future__ import annotations

import json
from typing import Any

CONDITION_VALUE_TYPES: tuple[str, ...] = ("BOOLEAN", "NUMBER", "TEXT", "LIST")

ELEMENT_ADVANCED_CONDITION_EVENT_TYPES: tuple[str, ...] = (
    "VISIBILITY",
    "ENABILITY",
    "REQUIRED",
    "MIN",
    "MAX",
    "MIN_LENGTH",
    "MAX_LENGTH",
    "PATTERN",
    "STYLE_CONDITION",
    "RELATED_COMPONENTVALUE",
)

VISIBILITY_MODES: tuple[str, ...] = ("VISIBLE", "NONVISIBLE", "CONDITIONAL")
ENABILITY_MODES: tuple[str, ...] = ("ENABALE", "DISABLE", "CONDITIONAL")

ADVANCED_CONDITION_MODEL = "ADVANCED_CONDITION"
CONDITION_VALUE_CONDITIONAL = "CONDITIONAL"
CONDITION_MODEL_COMPONENT_STATE = "COMPONENT_STATE"
CONDITION_MODEL_COMPONENT_PROPERTY = "COMPONENT_PROPERTY"
CONDITION_MODEL_REMOTE_API_OPERATION = "REMOTE_API_OPERATION"
CONDITION_MODEL_FORM_CONTROL = "FORM_CONTROL"
CONDITION_MODEL_FORMULA = "FORMULA"
CONDITION_MODEL_APP_STORE = "APP_STORE"

# Illustrative JsonLogic shape (stored as a string on ComponentCondition).
CONDITION_JSON_LOGIC_EXAMPLE: dict[str, Any] = {
    "or": [
        {
            "NOT_EXIST": {
                "var": '{"conditionValueType":"TEXT","guid":"<condition-guid>","label":"<label>"}'
            }
        },
        {
            "!=": [
                {
                    "var": '{"conditionValueType":"TEXT","guid":"<condition-guid>","label":"<label>"}'
                },
                None,
            ]
        },
    ]
}


def build_condition_var_reference(
    *,
    guid: str,
    label: str,
    condition_value_type: str,
) -> str:
    """String placed inside JsonLogic `var` — matches designer AdvanceCondition."""
    return json.dumps(
        {
            "conditionValueType": condition_value_type,
            "guid": guid,
            "label": label,
        },
        ensure_ascii=False,
    )


def to_mcp_condition_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Pass-through — callers must already use SCREAMING wire enums."""
    return dict(payload)


def to_mcp_set_component_condition_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return dict(payload)


def to_mcp_visibility_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return dict(payload)


def to_mcp_enability_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return dict(payload)


def normalize_condition_json(condition_json: str | dict[str, Any]) -> str:
    """Validate and serialize JsonLogic conditionJson for set_component_condition."""
    if isinstance(condition_json, dict):
        parsed = condition_json
    else:
        text = str(condition_json).strip()
        if not text:
            raise ValueError("condition_json must not be empty")
        parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise ValueError("condition_json must be a JSON object (JsonLogic)")
    return json.dumps(parsed, ensure_ascii=False, separators=(",", ":"))


def visibility_binding_block(*, supported: bool, reverse_label: bool = False) -> dict[str, Any]:
    if not supported:
        return {"supported": False}
    block: dict[str, Any] = {
        "supported": True,
        "description": (
            "Element show/hide (شرط نمایش). Stored on visibilityValue* on the component "
            "element record — not elementText.attrs.display. "
            "CONDITIONAL mode uses ComponentCondition with eventType VISIBILITY."
        ),
        "modes": list(VISIBILITY_MODES),
    }
    if reverse_label:
        block["reverseLabel"] = True
    return block


def enability_binding_block(*, supported: bool) -> dict[str, Any]:
    if not supported:
        return {"supported": False}
    return {
        "supported": True,
        "description": (
            "Element disabled state (شرط غیرفعال). Stored on enabilityValue* on the component "
            "element record — not elementText.attrs.disabled. "
            "CONDITIONAL mode uses ComponentCondition with eventType ENABILITY."
        ),
        "modes": list(ENABILITY_MODES),
    }
