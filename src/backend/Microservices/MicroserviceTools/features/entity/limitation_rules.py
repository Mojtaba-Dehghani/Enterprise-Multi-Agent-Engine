"""Operand rules for entity-property limitations."""
from __future__ import annotations

from features.entity.support import Response, failure

_ONE_OPERAND = frozenset(
    {"MIN", "MAX", "ONLY_WITH", "NOT_EQUAL", "REGULAR_EXPRESSION", "STRING_SIZE"}
)
_TWO_OPERANDS = frozenset(
    {"RANGE", "STRING_SIZE_WITH_RANGE", "DECIMAL_NUMBER"}
)


def validate_availability(
    limitation_type: str,
    response: Response,
) -> Response | None:
    """Ensure the limitation is allowed for the target property's current state."""
    if not response.get("success"):
        return response

    envelope = response.get("data")
    items = envelope.get("data") if isinstance(envelope, dict) else None
    if not isinstance(items, list):
        return failure("Upstream did not return available property limitations.")

    available_types = {
        item.get("id")
        for item in items
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    if limitation_type in available_types:
        return None

    required_hint = (
        " Required fields must be created or updated with required=True; "
        "NOT_NULL is not a general required-field limitation."
        if limitation_type == "NOT_NULL"
        else ""
    )
    return failure(
        f"{limitation_type} is not available for this entity property."
        f"{required_hint}"
    )


def validate_operands(
    limitation_type: str,
    first: str | None,
    second: str | None,
    related_property_id: str | None,
) -> Response | None:
    if limitation_type in _ONE_OPERAND and first is None:
        return failure(f"{limitation_type} requires limitationOperandFirst.")

    if limitation_type in _TWO_OPERANDS and (first is None or second is None):
        return failure(f"{limitation_type} requires both limitation operands.")

    if limitation_type == "BIGGER_THAN" and related_property_id is None:
        return failure("BIGGER_THAN requires relatedEntityPropertyId.")

    if limitation_type == "DECIMAL_NUMBER":
        return _validate_decimal_operands(first, second)
    return None


def _validate_decimal_operands(
    first: str | None,
    second: str | None,
) -> Response | None:
    try:
        if int(first or 0) > 38 or int(second or 0) > 38:
            return failure("DECIMAL_NUMBER operands cannot exceed 38.")
    except ValueError:
        return failure("DECIMAL_NUMBER operands must be integers.")
    return None
