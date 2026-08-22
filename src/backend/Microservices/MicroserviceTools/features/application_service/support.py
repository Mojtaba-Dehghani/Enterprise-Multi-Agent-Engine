"""Response normalization and strict request-scope helpers."""
from __future__ import annotations

from typing import Any, Iterable

from core.request_headers import incoming_header

Response = dict[str, Any]

_PUBLIC_APPLICATION_SERVICE_KEYS = {
    "operationType": "applicationServiceType",
    "entityBasedOperation": "entityBasedServiceType",
    "operationWithDependecy": "withDependency",
}


def failure(message: str) -> Response:
    return {"success": False, "error": message}


def strict_scoped_id(expected_resource_type: str) -> str | None:
    resource_type = incoming_header("resource-type")
    if not resource_type:
        return None
    normalized = resource_type.strip().upper().replace("-", "_")
    if normalized != expected_resource_type.upper().replace("-", "_"):
        return None
    return incoming_header("resource-ref-id")


def resolve_id(explicit_id: str | None, expected_resource_type: str) -> str | None:
    """An explicit ID always wins; the matching header is fallback only."""
    return explicit_id or strict_scoped_id(expected_resource_type)


def require_id(
    explicit_id: str | None,
    expected_resource_type: str,
    display_name: str,
) -> tuple[str | None, Response | None]:
    resolved = resolve_id(explicit_id, expected_resource_type)
    if not resolved:
        return None, failure(f"{display_name} is required.")
    return resolved, None


def upstream_value(response: Response) -> Any:
    """Return the business payload from the MCP and ServiceResponse envelopes."""
    value: Any = response.get("data")
    for _ in range(3):
        if not isinstance(value, dict) or "data" not in value:
            break
        value = value["data"]
    return value


def upstream_item(
    response: Response,
    resource_name: str,
) -> tuple[dict[str, Any] | None, Response | None]:
    if not response.get("success"):
        return None, response
    value = upstream_value(response)
    if not isinstance(value, dict):
        return None, failure(f"Upstream did not return {resource_name} details.")
    return value, None


def upstream_items(response: Response) -> list[dict[str, Any]]:
    if not response.get("success"):
        return []
    value: Any = response.get("data")
    for _ in range(4):
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
        if not isinstance(value, dict):
            return []
        for key in ("items", "results", "list"):
            candidate = value.get(key)
            if isinstance(candidate, list):
                return [item for item in candidate if isinstance(item, dict)]
        if "data" not in value:
            return []
        value = value["data"]
    return []


def created_guid(response: Response) -> str | None:
    value = upstream_value(response)
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in ("guid", "id", "resourceGuid"):
            if value.get(key):
                return str(value[key])
    return None


def compact(fields: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in fields.items() if value is not None}


def first_present(item: dict[str, Any], names: Iterable[str]) -> Any:
    for name in names:
        if item.get(name) is not None:
            return item[name]
    return None


def public_application_service_contract(value: Any) -> Any:
    """Keep legacy upstream naming at the Web.Api adapter boundary."""
    if isinstance(value, list):
        return [public_application_service_contract(item) for item in value]
    if not isinstance(value, dict):
        return value
    return {
        _PUBLIC_APPLICATION_SERVICE_KEYS.get(key, key): public_application_service_contract(
            item
        )
        for key, item in value.items()
    }
