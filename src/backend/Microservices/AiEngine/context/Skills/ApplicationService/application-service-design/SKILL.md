---
name: application-service-design
description: Design and implement entity-based or general ApplicationServices, CodeFlow, DTOs, Enums, and system-service calls.
---

# ApplicationService Design

1. Treat the context `applicationServiceId` as the existing service being edited; do not create another service.
2. For an exact canonical element type, create it directly. The local registry resolves upstream GUIDs, versions, placement rules, defaults, and connector definitions.
3. Search the local registry at most once only when the requested type is ambiguous. Never probe the upstream ElementType catalog or retry equivalent searches.
4. Create only missing elements. Idempotence uses logical type, connector variant, parent, placement, and stable name; `name` may be omitted to use the registry default.
5. Configure type-specific fields with `configuration`. Use specialized builders for SystemApplicationService and LIST_SYSTEM_ENTITY.
6. Treat each element's `valueStrategy` as authoritative. Use `inspect_application_service_element_values` only for an existing element whose inputs are unknown, then batch configuration and bindings through `configure_application_service_element_values`.
7. Use semantic condition trees with `all`/`any` groups; the tool converts them to Query Builder JSON.
8. Continue from the graph returned after each mutation; do not perform a redundant read after a successful create.

Canonical connector types are `REST_CONNECTOR`, `SQL_CONNECTOR`, and `ZIP_FILE_CONNECTOR`. They all map to the physical `CONNECTOR` type with different `connectorDefinitionId` values.

SystemApplicationService and SystemEnum are read-only catalogs. They can be referenced, not modified. Custom Enum items are changed through the full Enum update flow.

Value modes are `NONE`, `SYNC_INPUT_DTO`, `SYNC_SYSTEM_DTO`, `SYNC_ENTITY_METHOD`, `SYNC_BASE_DTO`, `CONNECTOR_PARAMETERS`, `SET_VALUE`, and `MANUAL_COLLECTION`. The semantic tool performs configure-before-sync validation, initializes values only when needed, reuses existing assignments, and returns a final bound/unbound report with the refreshed graph. Never generic-sync connectors or structural elements. Resume partial binding through the same semantic tool and its returned `resumeVariableAssignmentId`.
