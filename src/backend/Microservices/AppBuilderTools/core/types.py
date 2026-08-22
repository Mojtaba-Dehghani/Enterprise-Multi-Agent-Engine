"""Shared types for element MCP tools."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Literal

ElementStyleLocation = Literal["general", "xs", "sm", "md", "lg", "xl", "hover"]
ElementJsonInput = dict | str | None


async def normalize_json_input(data: ElementJsonInput):
    if isinstance(data, str):
        if data.strip() == "":
            return None
        return json.loads(data)
    return data


@dataclass(kw_only=True)
class ElementSectionInput:
    """attrs/style/validation/location payload shared by element create/update tools."""

    attrs: ElementJsonInput = None
    style: ElementJsonInput = None
    validation: ElementJsonInput = None
    location: ElementStyleLocation = "general"

    async def normalized_values(
        self,
    ) -> tuple[dict | None, dict | None, dict | None]:
        return (
            await normalize_json_input(self.attrs),
            await normalize_json_input(self.style),
            await normalize_json_input(self.validation),
        )


@dataclass(kw_only=True)
class NestedChildElementInput(ElementSectionInput):
    """Child payload for ``create_nested_elements``.

    Do **not** include ``parentElementId`` — children always attach to the newly
    created parent from ``element_input``.
    """

    elementType: str


@dataclass(kw_only=True)
class CreateElementInput(ElementSectionInput):
    """Create-element tool payload (``create_element`` / nested parent)."""

    elementType: str
    parentElementId: str
