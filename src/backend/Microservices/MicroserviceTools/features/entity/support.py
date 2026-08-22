"""Shared response, merge, and request-scope helpers."""
from __future__ import annotations

from typing import Any

from core.request_headers import incoming_header

Response = dict[str, Any]


def failure(message: str) -> Response:
    return {"success": False, "error": message}


def item_or_error(
    response: Response,
    *,
    resource_name: str,
) -> tuple[dict[str, Any] | None, Response | None]:
    if not response.get("success"):
        return None, response

    envelope = response.get("data")
    item = envelope.get("data") if isinstance(envelope, dict) else None
    if not isinstance(item, dict):
        return None, failure(f"Upstream did not return the current {resource_name}.")
    return item, None


def keep(current: dict[str, Any], field: str, replacement: Any) -> Any:
    return current.get(field) if replacement is None else replacement


def scoped_ref_id(*resource_types: str) -> str | None:
    resource_type = incoming_header("resource-type")
    if not resource_type:
        return None

    normalized = resource_type.strip().lower().replace("-", "_")
    accepted = {value.lower().replace("-", "_") for value in resource_types}
    if normalized not in accepted:
        return None
    return incoming_header("resource-ref-id")


def resolve_entity_id(explicit_id: str | None) -> str | None:
    return explicit_id or scoped_ref_id("entity")


def resolve_property_id(explicit_id: str | None) -> str | None:
    return explicit_id or scoped_ref_id(
        "entity_property",
        "entity_value_object_property",
    )


def required_nullability(required: bool | None) -> str | None:
    """Translate the business-facing required flag to the upstream enum."""
    if required is None:
        return None
    return "NOT_NULL" if required else "NULL"
