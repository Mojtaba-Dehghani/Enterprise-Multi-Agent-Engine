"""Platform scope update from Tools-emitted ``createdResource``.

Each successful create tool attaches::

    {"createdResource": {"type": "<ResourceType>", "id": "<guid>"}}

AiEngine only reads that field — no tool-name maps or payload-path digs.
"""
from __future__ import annotations

import json
import re
from typing import Any

from utils.resource_types import ALLOWED_RESOURCE_TYPES

GUID_RE = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
)
_NULL_GUID = "00000000-0000-0000-0000-000000000000"


def is_valid_resource_ref_id(value: str) -> bool:
    """True when *value* is a non-null UUID (Studio resource-ref-id shape)."""
    if not isinstance(value, str):
        return False
    guid = value.strip()
    if not GUID_RE.fullmatch(guid):
        return False
    return guid.lower() != _NULL_GUID


def _text_from_content_blocks(content: Any) -> str | None:
    """Extract JSON text from LangChain ToolMessage content blocks."""
    if isinstance(content, str):
        text = content.strip()
        return text or None
    if not isinstance(content, list):
        return None
    parts: list[str] = []
    for block in content:
        if isinstance(block, dict) and block.get("type") == "text":
            text = block.get("text")
            if isinstance(text, str) and text.strip():
                parts.append(text)
        elif isinstance(block, str) and block.strip():
            parts.append(block)
    joined = "".join(parts).strip()
    return joined or None


def _parse_tool_output(output: Any) -> dict[str, Any] | None:
    if output is None:
        return None
    if isinstance(output, dict):
        return output

    text: str | None = None
    if hasattr(output, "content"):
        text = _text_from_content_blocks(getattr(output, "content", None))
    elif isinstance(output, list):
        text = _text_from_content_blocks(output)
    elif isinstance(output, str):
        text = output.strip() or None

    if not text:
        return None
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _tool_success(output: Any) -> bool:
    parsed = _parse_tool_output(output)
    if not parsed:
        return True
    if "success" in parsed:
        return parsed["success"] is not False
    if parsed.get("isSuccessful") is False:
        return False
    data = parsed.get("data")
    if isinstance(data, dict) and data.get("isSuccessful") is False:
        return False
    return True


def _created_resource_envelope(
    parsed: dict[str, Any],
) -> tuple[str, str] | None:
    """Read Tools-emitted ``createdResource`` {type, id}."""
    cr = parsed.get("createdResource")
    if not isinstance(cr, dict):
        return None
    rtype = cr.get("type")
    rid = cr.get("id")
    if not isinstance(rtype, str) or not isinstance(rid, str):
        return None
    rtype = rtype.strip()
    rid = rid.strip()
    if rtype not in ALLOWED_RESOURCE_TYPES or not is_valid_resource_ref_id(rid):
        return None
    return rtype, rid


def resolve_scope_after_create(
    tool_name: str,
    tool_output: Any,
) -> tuple[str, str, str] | None:
    """Return (resource_type, resource_ref_id, reason) from ``createdResource`` only."""
    name = (tool_name or "").strip() or "tool"

    parsed = _parse_tool_output(tool_output)
    if not parsed:
        return None
    if not _tool_success(parsed):
        return None

    envelope = _created_resource_envelope(parsed)
    if not envelope:
        return None
    resource_type, guid = envelope
    return resource_type, guid, f"after:{name}"
