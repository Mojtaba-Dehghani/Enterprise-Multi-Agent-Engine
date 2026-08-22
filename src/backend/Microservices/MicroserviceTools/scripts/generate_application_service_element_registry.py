#!/usr/bin/env python3
"""Generate the local ApplicationService element registry.

The generated file is a runtime artifact. Its inputs are the authoritative
MicroserviceBuilder backend enum/seed data and the service-builder placement
contract. Runtime MCP calls must never depend on those source files.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any


ENUM_PATH = Path(
    "src/backend/Microservices/Common/MicroserviceBuilder.Abstractions/Enums/"
    "CodeFlowElementTypeItems.cs"
)
ELEMENT_SEED_PATH = Path(
    "src/backend/Microservices/Common/"
    "MicroserviceBuilder.Studio.InfraData.Common/Ef/MicroserviceBuilder/SeedData/"
    "SystemCodeFlowElementType/TblSystemCodeFlowElementTypeSeedData.cs"
)
CONNECTOR_SEED_PATH = Path(
    "src/backend/Microservices/Common/"
    "MicroserviceBuilder.Studio.InfraData.Common/Ef/MicroserviceBuilder/SeedData/"
    "ConnectorDefinition/TblConnectorDefinitionSeedData.cs"
)
FRONTEND_ELEMENTS_PATH = Path(
    "src/frontend/apps/service-builder/src/components/elements/index.ts"
)

SPECIALIZED_TOOLS = {
    "SYSTEM_APPLICATION_SERVICE": "add_system_application_service_call",
    "LIST_SYSTEM_ENTITY": "add_list_system_entity_call",
}
CONFIGURATION_FIELDS = {
    "SYSTEM_APPLICATION_SERVICE": (
        "systemApplicationServiceId",
        "localVariableName",
        "localVariableEnglishName",
        "codeFlowConfigSave",
    ),
    "LIST_SYSTEM_ENTITY": (
        "entityId",
        "applicationServiceId",
        "localVariableName",
        "localVariableEnglishName",
        "hasPaging",
        "hasDynamicPaging",
        "hasDynamicSorting",
        "codeFlowConfigSave",
    ),
    "RETURN": ("values", "codeFlowConfigSave"),
    "CUSTOM_CODE": ("jsonValue",),
}
CONNECTOR_VARIANTS = {
    0: {
        "elementType": "REST_CONNECTOR",
        "defaultName": "RestConnector",
        "aliases": ("REST", "HTTP_CONNECTOR", "HTTP_REST_CONNECTOR"),
        "configurationFields": (
            "url",
            "method",
            "headers",
            "timeout",
            "authentication",
            "retryPolicy",
            "validateSSL",
            "jsonValue",
        ),
    },
    1: {
        "elementType": "SQL_CONNECTOR",
        "defaultName": "SqlConnector",
        "aliases": ("DATABASE_CONNECTOR", "CONNECTOR_SQL"),
        "configurationFields": ("jsonValue",),
    },
    3: {
        "elementType": "ZIP_FILE_CONNECTOR",
        "defaultName": "ZipFileConnector",
        "aliases": ("ZIP_CONNECTOR",),
        "configurationFields": ("jsonValue",),
    },
}


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def _snake_case(value: str) -> str:
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", value)
    value = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", value)
    return value.replace("-", "_").upper()


def _unique(values: list[str]) -> list[str]:
    result: list[str] = []
    normalized: set[str] = set()
    for value in values:
        key = re.sub(r"[^A-Z0-9]", "", value.upper())
        if not value or key in normalized:
            continue
        normalized.add(key)
        result.append(value)
    return result


def _parse_enum(path: Path) -> list[dict[str, Any]]:
    text = _read(path)
    pattern = re.compile(
        r'\[EnumerationGuid\("(?P<guid>[^"]+)"\)\]\s*'
        r'(?P<attributes>(?:\[[^\r\n]+\]\s*)*)'
        r'(?P<name>[A-Za-z0-9_]+)\s*,',
        re.MULTILINE,
    )
    result: list[dict[str, Any]] = []
    for match in pattern.finditer(text):
        attributes = match.group("attributes")
        category = re.search(
            r"CodeFlowElementCategory\.([A-Za-z0-9_]+)", attributes
        )
        dependant = re.search(r"DependantElement\(([A-Za-z0-9_]+)\)", attributes)
        result.append(
            {
                "guid": match.group("guid").lower(),
                "upstreamElementType": match.group("name"),
                "elementType": _snake_case(match.group("name")),
                "family": _snake_case(category.group(1)) if category else "GENERIC",
                "deprecated": "[Deprecated(" in attributes,
                "attributeParent": (
                    _snake_case(dependant.group(1)) if dependant else None
                ),
            }
        )
    if not result:
        raise ValueError(f"No CodeFlow element enum values found in {path}")
    return result


def _parse_element_seed(path: Path) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for body in re.findall(
        r"new TblSystemCodeFlowElementType\s*\{(?P<body>.*?)\}\s*,?",
        _read(path),
        re.DOTALL,
    ):
        guid = re.search(r'Guid\s*=\s*Guid\.Parse\("([^"]+)"\)', body)
        if not guid:
            continue
        english_name = re.search(r'EnglishName\s*=\s*"([^"]*)"', body)
        dependent_id = re.search(
            r'DependentElementTypeId\s*=\s*Guid\.Parse\("([^"]+)"\)', body
        )

        def integer(field: str, default: int = 0) -> int:
            match = re.search(rf"\b{field}\s*=\s*(-?\d+)", body)
            return int(match.group(1)) if match else default

        result[guid.group(1).lower()] = {
            "englishName": english_name.group(1) if english_name else None,
            "dependentElementTypeId": (
                dependent_id.group(1).lower() if dependent_id else None
            ),
            "dependencyType": integer("DependantType"),
            "catalogType": integer("Type"),
            "uiAddable": bool(integer("Addable")),
            "hidden": bool(integer("Hidden")),
            "defaultPlacementInParent": integer("DefaultPlacementInParent"),
            "elementTypeVersion": integer("ElementTypeVersion", 1),
        }
    return result


def _parse_frontend_contract(
    path: Path,
) -> tuple[set[str], set[str], dict[str, set[str]]]:
    text = _read(path)
    enum_match = re.search(r"export enum ElementTypes\s*\{(.*?)\n\}", text, re.DOTALL)
    root_match = re.search(
        r"export const RootElements[^=]*=\s*\[(.*?)\];", text, re.DOTALL
    )
    drop_match = re.search(
        r"export const ElementTypesDroppablity[^=]*=\s*\{(.*?)\n\};",
        text,
        re.DOTALL,
    )
    if not enum_match or not root_match or not drop_match:
        raise ValueError(f"Could not parse frontend element contract in {path}")

    visible = set(re.findall(r"([A-Z][A-Z0-9_]*)\s*=", enum_match.group(1)))
    roots = set(re.findall(r"ElementTypes\.([A-Z][A-Z0-9_]*)", root_match.group(1)))
    parents: dict[str, set[str]] = defaultdict(set)
    for parent, children in re.findall(
        r"^\s*([A-Z][A-Z0-9_]*):\s*(RootElements|\[[^\]]*\])\s*,?",
        drop_match.group(1),
        re.MULTILINE,
    ):
        child_types = (
            roots
            if children == "RootElements"
            else set(re.findall(r"ElementTypes\.([A-Z][A-Z0-9_]*)", children))
        )
        for child in child_types:
            parents[child].add(parent)
    return visible, roots, parents


def _parse_connector_seed(path: Path) -> list[dict[str, Any]]:
    text = _read(path)
    starts = [match.start() for match in re.finditer(r"new TblConnectorDefinition", text)]
    result: list[dict[str, Any]] = []
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(text)
        body = text[start:end]
        guid = re.search(r'Guid\s*=\s*Guid\.Parse\("([^"]+)"\)', body)
        english_name = re.search(r'EnglishName\s*=\s*"([^"]*)"', body)
        connector_type = re.search(r"ConnectorType\s*=\s*(\d+)", body)
        if not guid or not english_name or not connector_type:
            continue
        result.append(
            {
                "guid": guid.group(1).lower(),
                "englishName": english_name.group(1),
                "connectorType": int(connector_type.group(1)),
            }
        )
    return result


def _physical_descriptors(root: Path) -> list[dict[str, Any]]:
    enum_items = _parse_enum(root / ENUM_PATH)
    seed = _parse_element_seed(root / ELEMENT_SEED_PATH)
    visible, roots, frontend_parents = _parse_frontend_contract(
        root / FRONTEND_ELEMENTS_PATH
    )
    descriptors: list[dict[str, Any]] = []
    for item in enum_items:
        metadata = seed.get(item["guid"], {})
        element_type = item["elementType"]
        allowed_parents = sorted(frontend_parents.get(element_type, set()))
        if element_type in roots:
            allowed_parents.insert(0, "ROOT")
        attribute_parent = item.get("attributeParent")
        if attribute_parent and attribute_parent not in allowed_parents:
            allowed_parents.append(attribute_parent)

        if element_type == "CONNECTOR":
            creation_mode = "ABSTRACT"
            creation_tool = None
        elif element_type in SPECIALIZED_TOOLS:
            creation_mode = "SPECIALIZED"
            creation_tool = SPECIALIZED_TOOLS[element_type]
        elif element_type in roots and not item["deprecated"]:
            creation_mode = "DIRECT"
            creation_tool = "create_application_service_element"
        else:
            creation_mode = "MANAGED"
            creation_tool = None

        english_name = metadata.get("englishName") or item["upstreamElementType"]
        descriptors.append(
            {
                **item,
                "name": english_name,
                "englishName": english_name,
                "defaultName": english_name,
                "aliases": _unique(
                    [element_type, item["upstreamElementType"], english_name]
                ),
                "creationMode": creation_mode,
                "creationTool": creation_tool,
                "allowedParents": allowed_parents,
                "configurationFields": list(
                    CONFIGURATION_FIELDS.get(element_type, ())
                ),
                "connectorDefinitionId": None,
                "frontendVisible": element_type in visible,
                "catalog": metadata,
            }
        )
    by_type = {item["elementType"]: item for item in descriptors}
    system_service = by_type.get("SYSTEM_APPLICATION_SERVICE")
    custom_service = by_type.get("APPLICATION_SERVICE")
    if system_service and custom_service:
        # The frontend renders both physical service-call variants through the
        # APPLICATION_SERVICE surface, so they share the same placements.
        system_service["allowedParents"] = list(custom_service["allowedParents"])
        system_service["frontendVisible"] = True
    return descriptors


def _connector_descriptors(
    root: Path, physical: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    connector = next(
        item for item in physical if item["elementType"] == "CONNECTOR"
    )
    result: list[dict[str, Any]] = []
    for definition in _parse_connector_seed(root / CONNECTOR_SEED_PATH):
        variant = CONNECTOR_VARIANTS.get(definition["connectorType"])
        if variant is None:
            continue
        result.append(
            {
                **connector,
                "elementType": variant["elementType"],
                "name": definition["englishName"],
                "englishName": definition["englishName"],
                "defaultName": variant["defaultName"],
                "aliases": _unique(
                    [
                        variant["elementType"],
                        definition["englishName"],
                        *variant["aliases"],
                    ]
                ),
                "creationMode": "DIRECT",
                "creationTool": "create_application_service_element",
                "configurationFields": list(variant["configurationFields"]),
                "connectorDefinitionId": definition["guid"],
                "connectorType": definition["connectorType"],
                "frontendVisible": True,
            }
        )
    return result


def generate(microservicebuilder_root: Path) -> dict[str, Any]:
    physical = _physical_descriptors(microservicebuilder_root)
    descriptors = [*physical, *_connector_descriptors(microservicebuilder_root, physical)]
    descriptors.sort(key=lambda item: (item["elementType"], item["guid"]))
    return {
        "schemaVersion": 1,
        "source": "MicroserviceBuilder CodeFlow enum, seed data, and frontend placement contract",
        "elements": descriptors,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--microservicebuilder-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    registry = generate(args.microservicebuilder_root.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(registry, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
