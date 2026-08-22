"""Idempotent and resumable ApplicationService CodeFlow graph operations."""
from __future__ import annotations

import json
from typing import Any

from core.payloads import list_query_payload, omit_none
from core.upstream import call_upstream
from features.application_service.element_registry import load_element_registry
from features.application_service.support import (
    created_guid,
    failure,
    require_id,
    upstream_item,
    upstream_items,
    upstream_value,
)

_GRAPH_GET = "codeFlowGraph_get"
_ELEMENT_LIST = "applicationServiceElement_list"
_ELEMENT_GET = "applicationServiceElement_get"
_ELEMENT_CREATE = "applicationServiceElement_create"
_ELEMENT_UPDATE = "applicationServiceElement_update"
_ELEMENT_DELETE = "applicationServiceElement_delete"
_ELEMENT_CLONE = "applicationServiceElement_clone"
_ELEMENT_MOVE = "applicationServiceElement_changeParentOrder"
_VALUE_SYNC = "applicationServiceElement_valueSync"
_VALUE_AUTO_MAP = "applicationServiceElement_valueAutoMap"
_REFERENCES_LIST = "applicationServiceElementRefrences_list"

_CONFIGURATION_ALIASES = {
    "systemApplicationServiceId": "applicationServiceId",
}


async def get_application_service_graph(applicationServiceId: str | None = None):
    """Read the current CodeFlow graph. Explicit ID wins over matching scope."""
    resolved, error = require_id(
        applicationServiceId,
        "APPLICATION_SERVICE",
        "applicationServiceId",
    )
    if error:
        return error
    return await call_upstream(
        tool_name=_GRAPH_GET,
        payload={"ownerApplicationServiceId": resolved},
    )


async def list_application_service_elements(
    applicationServiceId: str | None = None,
    parentElementId: str | None = None,
    page: int | None = None,
    pageSize: int | None = None,
):
    """List CodeFlow elements within one ApplicationService."""
    resolved, error = require_id(
        applicationServiceId,
        "APPLICATION_SERVICE",
        "applicationServiceId",
    )
    if error:
        return error
    return await call_upstream(
        tool_name=_ELEMENT_LIST,
        payload=list_query_payload(
            ownerApplicationServiceId=resolved,
            parentId=parentElementId,
            page=page,
            pageSize=pageSize,
        ),
    )


async def get_application_service_element(guid: str):
    """Get one CodeFlow element and its current configuration."""
    return await call_upstream(tool_name=_ELEMENT_GET, payload={"guid": guid})


async def list_application_service_element_references(
    applicationElementId: str,
    applicationServiceId: str,
):
    """List references before a potentially destructive element mutation."""
    return await call_upstream(
        tool_name=_REFERENCES_LIST,
        payload={
            "applicationElementId": applicationElementId,
            "applicationServiceId": applicationServiceId,
        },
    )


def _graph_nodes(response: dict[str, Any]) -> list[dict[str, Any]]:
    value = upstream_value(response)
    if isinstance(value, dict):
        nodes = value.get("nodes") or value.get("nodeList")
        if isinstance(nodes, list):
            return [node for node in nodes if isinstance(node, dict)]
    return upstream_items(response)


def _same_element(
    node: dict[str, Any],
    *,
    element_type_identities: tuple[str, ...],
    connector_definition_id: str | None,
    parent_id: str | None,
    placement: str | None,
    name: str,
) -> bool:
    node_type = _normalized_identity(
        node.get("codeFlowElementTypeId")
        or node.get("elementTypeId")
        or node.get("codeFlowElementType")
        or node.get("elementType")
        or node.get("type")
        or ""
    )
    accepted_types = {
        _normalized_identity(identity)
        for identity in element_type_identities
        if identity
    }
    if node_type not in accepted_types:
        return False
    if connector_definition_id:
        connector = node.get("connectorDefinition")
        node_connector_id = node.get("connectorDefinitionId")
        if not node_connector_id and isinstance(connector, dict):
            node_connector_id = connector.get("guid") or connector.get("id")
        metadata = node.get("metadata")
        if not node_connector_id and isinstance(metadata, dict):
            node_connector_id = metadata.get("connectorDefinitionId")
        if _normalized_identity(node_connector_id) != _normalized_identity(
            connector_definition_id
        ):
            return False
    node_parent = node.get("parentElementId") or node.get("parentNodeId")
    if str(node_parent or "") != str(parent_id or ""):
        return False
    node_placement = node.get("placementInParent") or node.get("placement")
    if placement is not None and _normalized_identity(node_placement) != _normalized_identity(placement):
        return False
    node_name = node.get("name") or node.get("label")
    return node_name == name


def _node_id(node: dict[str, Any]) -> str | None:
    value = node.get("elementGuid") or node.get("guid") or node.get("id")
    return str(value) if value else None


def _node_element_type(node: dict[str, Any]) -> str | None:
    value = (
        node.get("codeFlowElementTypeId")
        or node.get("elementTypeId")
        or node.get("codeFlowElementType")
        or node.get("elementType")
        or node.get("type")
    )
    return str(value) if value else None


def _normalized_identity(value: Any) -> str:
    return "".join(
        character
        for character in str(value or "").upper()
        if character.isalnum()
    )


def _configuration_value(
    details: dict[str, Any],
    key: str,
) -> tuple[bool, Any]:
    candidate_keys = (key, _CONFIGURATION_ALIASES.get(key, key))
    for candidate in candidate_keys:
        if candidate in details:
            return True, details[candidate]

    raw_json = details.get("jsonValue")
    if isinstance(raw_json, str) and raw_json:
        try:
            decoded = json.loads(raw_json)
        except (TypeError, ValueError):
            decoded = None
        if isinstance(decoded, dict):
            lowered = {str(name).lower(): value for name, value in decoded.items()}
            for candidate in candidate_keys:
                if candidate.lower() in lowered:
                    return True, lowered[candidate.lower()]
    return False, None


def _same_configuration_value(current: Any, expected: Any) -> bool:
    if current == expected:
        return True
    if isinstance(current, str) and isinstance(expected, str):
        return current.casefold() == expected.casefold()
    return False


def _configuration_requires_update(
    details: dict[str, Any],
    configuration: dict[str, Any],
) -> bool:
    comparable = {
        key: value
        for key, value in configuration.items()
        if key != "codeFlowConfigSave"
    }
    if not comparable:
        return False
    for key, expected in comparable.items():
        found, current = _configuration_value(details, key)
        if not found or not _same_configuration_value(current, expected):
            return True
    return False


async def _result_with_graph(
    application_service_id: str,
    mutation: dict[str, Any],
    *,
    element_id: str | None = None,
    resumed: bool = False,
):
    graph = await get_application_service_graph(application_service_id)
    if not graph.get("success"):
        return graph
    return {
        "success": True,
        "data": {
            "elementId": element_id,
            "resumed": resumed,
            "mutation": mutation.get("data"),
            "graph": graph.get("data"),
        },
    }


async def create_application_service_element(
    elementType: str,
    applicationServiceId: str | None = None,
    parentElementId: str | None = None,
    placementInParent: str | None = None,
    order: int | None = None,
    name: str | None = None,
    description: str | None = None,
    configuration: dict[str, Any] | None = None,
):
    """Create a known logical ElementType idempotently and return its graph."""
    resolved, scope_error = require_id(
        applicationServiceId,
        "APPLICATION_SERVICE",
        "applicationServiceId",
    )
    if scope_error:
        return scope_error
    registry, registry_error = await load_element_registry()
    if registry_error:
        return registry_error
    assert registry is not None
    descriptor = registry.resolve(elementType)
    if descriptor is None:
        suggestions = registry.suggestions(elementType)
        suffix = f" Try one of: {', '.join(suggestions)}." if suggestions else ""
        return failure(f"Unknown CodeFlow ElementType: {elementType}.{suffix}")
    if not descriptor.can_create:
        suggestions = registry.search(query=descriptor.family)
        suggestion_names = [item.element_type for item in suggestions[:5]]
        suffix = (
            f" Use one of: {', '.join(suggestion_names)}."
            if suggestion_names
            else ""
        )
        return failure(
            f"{descriptor.element_type} has creation mode {descriptor.creation_mode} "
            f"and cannot be added directly.{suffix}"
        )
    element_name = name or descriptor.default_name

    current_graph = await get_application_service_graph(resolved)
    if not current_graph.get("success"):
        return current_graph
    graph_nodes = _graph_nodes(current_graph)
    parent_type: str | None = None
    if parentElementId:
        parent = next(
            (node for node in graph_nodes if _node_id(node) == str(parentElementId)),
            None,
        )
        if parent is None:
            return failure(f"Parent CodeFlow element was not found: {parentElementId}")
        parent_type = _node_element_type(parent)
    if not descriptor.accepts_parent(parent_type):
        parent_label = parent_type or "ROOT"
        return failure(
            f"{descriptor.element_type} cannot be placed under {parent_label}. "
            f"Allowed parents: {', '.join(descriptor.allowed_parents)}"
        )

    type_identities = (
        descriptor.guid,
        descriptor.element_type,
        descriptor.upstream_element_type,
        descriptor.name,
        descriptor.english_name,
        *descriptor.aliases,
    )
    existing = next(
        (
            node
            for node in graph_nodes
            if _same_element(
                node,
                element_type_identities=type_identities,
                connector_definition_id=descriptor.connector_definition_id,
                parent_id=parentElementId,
                placement=placementInParent,
                name=element_name,
            )
        ),
        None,
    )
    if existing:
        existing_id = _node_id(existing)
        if not existing_id:
            return failure("Existing CodeFlow element is missing its guid.")
        if configuration:
            details_response = await get_application_service_element(existing_id)
            details, details_error = upstream_item(
                details_response,
                "ApplicationService element",
            )
            if details_error:
                return details_error
            assert details is not None
            if _configuration_requires_update(details, configuration):
                configured = await call_upstream(
                    tool_name=_ELEMENT_UPDATE,
                    payload={
                        **configuration,
                        "guid": existing_id,
                        "ownerApplicationServiceId": resolved,
                        "codeFlowElementTypeId": descriptor.guid,
                    },
                )
                if not configured.get("success"):
                    return configured
        return await _result_with_graph(
            resolved,
            {"data": None},
            element_id=existing_id,
            resumed=True,
        )

    create_payload = omit_none(
        ownerApplicationServiceId=resolved,
        codeFlowElementTypeId=descriptor.guid,
        parentElementId=parentElementId,
        placementInParent=placementInParent,
        order=order if order is not None else 0,
        status="ACTIVE",
        codeFlowElementVersion=descriptor.element_type_version,
        connectorDefinitionId=descriptor.connector_definition_id,
        name=element_name,
        description=description,
    )
    mutation = await call_upstream(tool_name=_ELEMENT_CREATE, payload=create_payload)
    if not mutation.get("success"):
        return mutation
    element_id = created_guid(mutation)
    if element_id and configuration:
        configured = await call_upstream(
            tool_name=_ELEMENT_UPDATE,
            payload={
                **configuration,
                "guid": element_id,
                "ownerApplicationServiceId": resolved,
                "codeFlowElementTypeId": descriptor.guid,
            },
        )
        if not configured.get("success"):
            return configured
    return await _result_with_graph(resolved, mutation, element_id=element_id)


async def configure_application_service_element(
    guid: str,
    configuration: dict[str, Any],
    applicationServiceId: str | None = None,
):
    """Apply catalog-specific configuration without a client-side field switch."""
    resolved, error = require_id(
        applicationServiceId,
        "APPLICATION_SERVICE",
        "applicationServiceId",
    )
    if error:
        return error
    if not configuration:
        return failure("configuration must contain at least one field.")
    details_response = await get_application_service_element(guid)
    details, details_error = upstream_item(
        details_response,
        "ApplicationService element",
    )
    if details_error:
        return details_error
    assert details is not None
    element_type_id = details.get("codeFlowElementTypeId")
    if not element_type_id:
        return failure("ApplicationService element type could not be resolved.")
    if not _configuration_requires_update(details, configuration):
        return await _result_with_graph(
            resolved,
            {"data": None},
            element_id=guid,
            resumed=True,
        )
    mutation = await call_upstream(
        tool_name=_ELEMENT_UPDATE,
        payload={
            **configuration,
            "guid": guid,
            "ownerApplicationServiceId": resolved,
            "codeFlowElementTypeId": element_type_id,
        },
    )
    if not mutation.get("success"):
        return mutation
    return await _result_with_graph(resolved, mutation, element_id=guid)


async def move_application_service_element(
    guid: str,
    parentElementId: str | None,
    order: int,
    applicationServiceId: str | None = None,
):
    """Move/reorder one CodeFlow element and return the refreshed graph."""
    resolved, error = require_id(
        applicationServiceId,
        "APPLICATION_SERVICE",
        "applicationServiceId",
    )
    if error:
        return error
    mutation = await call_upstream(
        tool_name=_ELEMENT_MOVE,
        payload=omit_none(
            elementId=guid,
            newParentElement=parentElementId,
            newOrder=order,
        ),
    )
    if not mutation.get("success"):
        return mutation
    return await _result_with_graph(resolved, mutation, element_id=guid)


async def clone_application_service_elements(
    elementIds: list[str],
    applicationServiceId: str | None = None,
    parentElementId: str | None = None,
):
    """Clone selected elements; backend owns dependency-safe clone semantics."""
    resolved, error = require_id(
        applicationServiceId,
        "APPLICATION_SERVICE",
        "applicationServiceId",
    )
    if error:
        return error
    if not elementIds:
        return failure("elementIds cannot be empty.")
    mutation = await call_upstream(
        tool_name=_ELEMENT_CLONE,
        payload=omit_none(
            elementGuids=elementIds,
            parentId=parentElementId,
        ),
    )
    if not mutation.get("success"):
        return mutation
    return await _result_with_graph(resolved, mutation)


async def delete_application_service_element(
    guid: str,
    applicationServiceId: str | None = None,
):
    """Delete only an unreferenced element and return the refreshed graph."""
    resolved, error = require_id(
        applicationServiceId,
        "APPLICATION_SERVICE",
        "applicationServiceId",
    )
    if error:
        return error
    references = await list_application_service_element_references(guid, resolved)
    if not references.get("success"):
        return references
    referenced_by = upstream_items(references)
    if referenced_by:
        return failure(
            f"Element is referenced by {len(referenced_by)} item(s); remove references first."
        )
    mutation = await call_upstream(tool_name=_ELEMENT_DELETE, payload={"guid": guid})
    if not mutation.get("success"):
        return mutation
    return await _result_with_graph(resolved, mutation)


async def sync_application_service_element_values(
    guid: str,
    applicationServiceId: str | None = None,
):
    """Synchronize element inputs from its selected ApplicationService contract."""
    resolved, error = require_id(
        applicationServiceId,
        "APPLICATION_SERVICE",
        "applicationServiceId",
    )
    if error:
        return error
    mutation = await call_upstream(tool_name=_VALUE_SYNC, payload={"guid": guid})
    if not mutation.get("success"):
        return mutation
    return await _result_with_graph(resolved, mutation, element_id=guid)


async def auto_map_application_service_element_values(
    guid: str,
    applicationServiceId: str | None = None,
):
    """Ask the backend to auto-map compatible element inputs."""
    resolved, error = require_id(
        applicationServiceId,
        "APPLICATION_SERVICE",
        "applicationServiceId",
    )
    if error:
        return error
    mutation = await call_upstream(tool_name=_VALUE_AUTO_MAP, payload={"guid": guid})
    if not mutation.get("success"):
        return mutation
    return await _result_with_graph(resolved, mutation, element_id=guid)


READ_TOOLS = (
    get_application_service_graph,
    list_application_service_elements,
    get_application_service_element,
    list_application_service_element_references,
)
WRITE_TOOLS = (
    create_application_service_element,
    configure_application_service_element,
    move_application_service_element,
    clone_application_service_elements,
    delete_application_service_element,
    sync_application_service_element_values,
    auto_map_application_service_element_values,
)
