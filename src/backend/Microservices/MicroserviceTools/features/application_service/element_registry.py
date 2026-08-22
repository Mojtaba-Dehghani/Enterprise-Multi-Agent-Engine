"""Local, typed registry for ApplicationService CodeFlow elements."""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from features.application_service.support import failure

_REGISTRY_PATH = Path(__file__).with_name("data") / "element_registry.json"
_VALUE_STRATEGY_PATH = Path(__file__).with_name("data") / "element_value_strategies.json"
_CREATABLE_MODES = frozenset({"DIRECT", "SPECIALIZED"})


def _normalize(value: Any) -> str:
    return "".join(
        character
        for character in str(value or "").upper()
        if character.isalnum()
    )


@dataclass(frozen=True)
class ElementValueStrategy:
    mode: str
    configure_before_sync: tuple[str, ...]
    sync_action: str | None
    initialization_mode: str
    auto_map_policy: str
    identity_fields: tuple[str, ...]
    supports_manual_items: bool
    supports_reorder: bool
    supports_base_dto_sync: bool
    output_mode: str
    supported_sources: tuple[str, ...]

    def to_public_contract(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "configureBeforeSync": list(self.configure_before_sync),
            "syncAction": self.sync_action,
            "initializationMode": self.initialization_mode,
            "autoMapPolicy": self.auto_map_policy,
            "identityFields": list(self.identity_fields),
            "supportsManualItems": self.supports_manual_items,
            "supportsReorder": self.supports_reorder,
            "supportsBaseDtoSync": self.supports_base_dto_sync,
            "outputMode": self.output_mode,
            "supportedSources": list(self.supported_sources),
        }


@dataclass(frozen=True)
class ElementDescriptor:
    element_type: str
    guid: str
    upstream_element_type: str
    name: str
    english_name: str
    family: str
    creation_mode: str
    creation_tool: str | None
    default_name: str
    allowed_parents: tuple[str, ...]
    configuration_fields: tuple[str, ...]
    connector_definition_id: str | None
    element_type_version: int
    aliases: tuple[str, ...]
    value_strategy: ElementValueStrategy

    @classmethod
    def from_registry(
        cls,
        item: dict[str, Any],
        value_strategy: ElementValueStrategy,
    ) -> "ElementDescriptor":
        catalog = item.get("catalog")
        if not isinstance(catalog, dict):
            catalog = {}
        return cls(
            element_type=str(item.get("elementType") or ""),
            guid=str(item.get("guid") or ""),
            upstream_element_type=str(item.get("upstreamElementType") or ""),
            name=str(item.get("name") or ""),
            english_name=str(item.get("englishName") or ""),
            family=str(item.get("family") or "GENERIC"),
            creation_mode=str(item.get("creationMode") or "MANAGED"),
            creation_tool=(
                str(item["creationTool"]) if item.get("creationTool") else None
            ),
            default_name=str(
                item.get("defaultName")
                or item.get("englishName")
                or item.get("elementType")
                or "Element"
            ),
            allowed_parents=tuple(
                str(value) for value in item.get("allowedParents") or []
            ),
            configuration_fields=tuple(
                str(value) for value in item.get("configurationFields") or []
            ),
            connector_definition_id=(
                str(item["connectorDefinitionId"])
                if item.get("connectorDefinitionId")
                else None
            ),
            element_type_version=int(catalog.get("elementTypeVersion") or 1),
            aliases=tuple(str(value) for value in item.get("aliases") or []),
            value_strategy=value_strategy,
        )

    @property
    def can_create(self) -> bool:
        return self.creation_mode in _CREATABLE_MODES

    def accepts_parent(self, parent_type: str | None) -> bool:
        if not self.allowed_parents:
            return True
        candidate = _normalize(parent_type or "ROOT")
        return any(_normalize(parent) == candidate for parent in self.allowed_parents)

    def to_public_contract(self) -> dict[str, Any]:
        return {
            "elementType": self.element_type,
            "guid": self.guid,
            "upstreamElementType": self.upstream_element_type,
            "name": self.name,
            "englishName": self.english_name,
            "family": self.family,
            "creationMode": self.creation_mode,
            "creationTool": self.creation_tool,
            "defaultName": self.default_name,
            "allowedParents": list(self.allowed_parents),
            "configurationFields": list(self.configuration_fields),
            "connectorDefinitionId": self.connector_definition_id,
            "elementTypeVersion": self.element_type_version,
            "aliases": list(self.aliases),
            "valueStrategy": self.value_strategy.to_public_contract(),
        }

    def to_summary_contract(self) -> dict[str, Any]:
        return {
            "elementType": self.element_type,
            "family": self.family,
            "creationMode": self.creation_mode,
            "creationTool": self.creation_tool,
            "defaultName": self.default_name,
            "configurationFields": list(self.configuration_fields),
            "valueStrategy": self.value_strategy.to_public_contract(),
        }


class ElementRegistry:
    def __init__(self, descriptors: list[ElementDescriptor]):
        self._descriptors = tuple(
            sorted(descriptors, key=lambda descriptor: descriptor.element_type)
        )
        self._by_key: dict[str, ElementDescriptor] = {}
        for descriptor in self._descriptors:
            keys = (
                descriptor.element_type,
                descriptor.guid,
                descriptor.connector_definition_id,
                descriptor.upstream_element_type,
                descriptor.name,
                descriptor.english_name,
                *descriptor.aliases,
            )
            for key in keys:
                if key:
                    self._by_key.setdefault(_normalize(key), descriptor)

    @property
    def descriptors(self) -> tuple[ElementDescriptor, ...]:
        return self._descriptors

    def resolve(self, element_type: str) -> ElementDescriptor | None:
        return self._by_key.get(_normalize(element_type))

    def search(
        self,
        *,
        query: str | None = None,
        family: str | None = None,
        creation_mode: str | None = None,
        include_managed: bool = False,
    ) -> list[ElementDescriptor]:
        query_key = _normalize(query)
        family_key = _normalize(family)
        mode_key = _normalize(creation_mode)
        matches: list[tuple[int, ElementDescriptor]] = []
        for descriptor in self._descriptors:
            if not include_managed and not descriptor.can_create:
                continue
            if family_key and _normalize(descriptor.family) != family_key:
                continue
            if mode_key and _normalize(descriptor.creation_mode) != mode_key:
                continue
            searchable = (
                descriptor.element_type,
                descriptor.upstream_element_type,
                descriptor.name,
                descriptor.english_name,
                *descriptor.aliases,
            )
            normalized = [_normalize(value) for value in searchable if value]
            if query_key:
                if query_key in normalized:
                    score = 0
                elif any(value.startswith(query_key) for value in normalized):
                    score = 1
                elif any(query_key in value for value in normalized):
                    score = 2
                else:
                    continue
            else:
                score = 0
            matches.append((score, descriptor))
        return [
            descriptor
            for _, descriptor in sorted(
                matches,
                key=lambda match: (match[0], match[1].element_type),
            )
        ]

    def suggestions(self, element_type: str, limit: int = 5) -> list[str]:
        query = _normalize(element_type)
        scored: list[tuple[int, str]] = []
        query_tokens = {
            token
            for token in str(element_type).upper().replace("-", "_").split("_")
            if token
        }
        for descriptor in self._descriptors:
            if not descriptor.can_create:
                continue
            candidate = _normalize(descriptor.element_type)
            candidate_tokens = set(descriptor.element_type.split("_"))
            shared_tokens = len(query_tokens & candidate_tokens)
            if query and (query in candidate or candidate in query):
                distance = 0
            elif shared_tokens:
                distance = 10 - shared_tokens
            else:
                distance = 100 + abs(len(candidate) - len(query))
            scored.append((distance, descriptor.element_type))
        return [name for _, name in sorted(scored)[:limit]]


@lru_cache(maxsize=1)
def _local_registry() -> ElementRegistry:
    document = json.loads(_REGISTRY_PATH.read_text(encoding="utf-8"))
    strategy_document = json.loads(_VALUE_STRATEGY_PATH.read_text(encoding="utf-8"))
    if document.get("schemaVersion") != 1:
        raise ValueError("Unsupported ApplicationService element registry schema.")
    if strategy_document.get("schemaVersion") != 1:
        raise ValueError("Unsupported ApplicationService value strategy schema.")
    items = document.get("elements")
    if not isinstance(items, list) or not items:
        raise ValueError("ApplicationService element registry is empty.")
    source_types = tuple(str(value) for value in strategy_document.get("sourceTypes") or [])
    strategy_templates = strategy_document.get("strategies")
    family_defaults = strategy_document.get("familyDefaults")
    element_overrides = strategy_document.get("elementOverrides")
    if not isinstance(strategy_templates, dict) or not isinstance(family_defaults, dict):
        raise ValueError("ApplicationService value strategies are incomplete.")
    if not isinstance(element_overrides, dict):
        element_overrides = {}

    def resolve_strategy(item: dict[str, Any]) -> ElementValueStrategy:
        element_type = str(item.get("elementType") or "")
        family = str(item.get("family") or "")
        override = element_overrides.get(element_type)
        if isinstance(override, dict):
            strategy_name = str(override.get("strategy") or "")
            strategy_override = override
        else:
            strategy_name = str(
                override
                or family_defaults.get(family)
                or strategy_document.get("defaultStrategy")
                or "NONE"
            )
            strategy_override = {}
        template = strategy_templates.get(strategy_name)
        if not isinstance(template, dict):
            raise ValueError(f"Unknown value strategy {strategy_name} for {element_type}.")
        merged = {**template, **strategy_override}
        supported = merged.get("supportedSources")
        if supported == "ALL":
            supported = source_types
        return ElementValueStrategy(
            mode=str(merged.get("mode") or strategy_name),
            configure_before_sync=tuple(
                str(value) for value in merged.get("configureBeforeSync") or []
            ),
            sync_action=(str(merged["syncAction"]) if merged.get("syncAction") else None),
            initialization_mode=str(merged.get("initializationMode") or "NONE"),
            auto_map_policy=str(merged.get("autoMapPolicy") or "NEVER"),
            identity_fields=tuple(str(value) for value in merged.get("identityFields") or []),
            supports_manual_items=bool(merged.get("supportsManualItems")),
            supports_reorder=bool(merged.get("supportsReorder")),
            supports_base_dto_sync=bool(merged.get("supportsBaseDtoSync")),
            output_mode=str(merged.get("outputMode") or "NONE"),
            supported_sources=tuple(str(value) for value in supported or []),
        )

    return ElementRegistry(
        [
            ElementDescriptor.from_registry(item, resolve_strategy(item))
            for item in items
            if isinstance(item, dict)
        ]
    )


async def load_element_registry() -> tuple[ElementRegistry | None, dict[str, Any] | None]:
    """Load the checked-in registry without any upstream tool call."""
    try:
        return _local_registry(), None
    except (OSError, TypeError, ValueError, json.JSONDecodeError) as error:
        return None, failure(f"ApplicationService element registry is invalid: {error}")


async def list_application_service_element_types(
    query: str | None = None,
    family: str | None = None,
    creationMode: str | None = None,
    includeManaged: bool = False,
):
    """Search the local CodeFlow registry; no upstream catalog call is made."""
    registry, error = await load_element_registry()
    if error:
        return error
    assert registry is not None
    matches = registry.search(
        query=query,
        family=family,
        creation_mode=creationMode,
        include_managed=includeManaged,
    )
    return {
        "success": True,
        "data": [descriptor.to_summary_contract() for descriptor in matches],
    }


async def get_application_service_element_type(elementType: str):
    """Resolve one logical CodeFlow type, alias, upstream name, or GUID locally."""
    registry, error = await load_element_registry()
    if error:
        return error
    assert registry is not None
    descriptor = registry.resolve(elementType)
    if descriptor is None:
        suggestions = registry.suggestions(elementType)
        return {
            "success": False,
            "error": f"Unknown CodeFlow ElementType: {elementType}",
            "data": {"suggestions": suggestions},
        }
    return {"success": True, "data": descriptor.to_public_contract()}


READ_TOOLS = (
    list_application_service_element_types,
    get_application_service_element_type,
)
