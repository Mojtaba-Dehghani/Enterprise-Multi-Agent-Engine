"""Which MCP tools each agent may call — enforced in factory, not only in prompts."""
from __future__ import annotations

from typing import Any

import settings

# upload-server (/upload) — read user-uploaded files by session id
_UPLOAD_READ = frozenset({"read_uploaded_file"})

# element-server (/element)
_ELEMENT_READ = frozenset(
    {
        "get_elements",
        "get_element_data",
        "get_all_elements_data",
        "get_elementType_data",
    }
)

_ELEMENT_WRITE = frozenset(
    {
        "create_element",
        "create_nested_elements",
        "update_element_attrs",
        "update_element_style",
        "update_element_validation",
        "update_element_name",
        "embed_component",
        "delete_element",
        "paste_element",
        "move_element",
        "connect_element_data_source_to_property",
        "connect_element_data_source_to_state",
        "connect_element_data_source_to_constant",
        "connect_element_data_source_to_program_assistant",
        "connect_element_data_source_to_api",
        "connect_element_data_source_to_app_store",
        "connect_element_data_list_to_state",
        "connect_element_data_list_to_constant",
        "connect_element_data_list_to_program_assistant",
        "connect_element_data_list_to_api",
        "connect_element_data_list_to_app_store",
        "connect_element_dynamic_attr_to_state",
        "connect_element_dynamic_attr_to_property",
        "connect_element_dynamic_attr_to_form",
        "connect_element_dynamic_attr_to_constant",
        "connect_element_dynamic_attr_to_program_assistant",
        "connect_element_dynamic_attr_to_app_store",
        "set_element_design_system_component",
        "clear_element_design_system_component",
        "set_element_visibility_advanced_mode",
        "set_element_enability_advanced_mode",
    }
)

# component-server (/component)
_COMPONENT_READ = frozenset(
    {
        "resolve_component",
        "list_component_problems",
        "list_component_states",
        "get_component_state",
        "list_component_properties",
        "get_component_property",
        "list_component_api_services",
        "list_javascript_functions",
        "get_component_api_service",
        "get_javascript_function",
        "get_java_script_parameter_list",
        "get_java_script_parameter",
    }
)

_COMPONENT_WRITE = frozenset(
    {
        "update_component",
        "create_component_state",
        "update_component_state",
        "delete_component_state",
        "create_component_property",
        "update_component_property",
        "delete_component_property",
        "add_api_to_component",
        "create_javascript_function",
        "update_component_api_service",
        "update_javascript_function",
        "update_javascript_function_code",
        "remove_api_from_component",
        "delete_javascript_function",
        "create_javascript_function_parameter",
        "update_javascript_function_parameter",
        "delete_javascript_function_parameter",
    }
)

# component-code-server (/component-code)
_COMPONENT_CODE_READ = frozenset({"get_component_code"})
_COMPONENT_CODE_WRITE = frozenset({"update_component_code"})

# event-server (/event)
_EVENT_READ = frozenset(
    {
        "list_component_load_events",
        "list_component_value_change_events",
        "list_element_events",
        "get_element_event_kinds",
        "get_component_event",
        "list_event_operations",
        "get_event_operation",
        "list_event_operation_inputs",
    }
)
_EVENT_WRITE = frozenset(
    {
        "create_component_load_event",
        "create_component_value_change_event",
        "create_element_event",
        "update_component_load_event",
        "update_component_value_change_event",
        "update_element_event",
        "delete_component_event",
        "create_event_operation_alert",
        "create_event_operation_confirm",
        "create_event_operation_navigate",
        "create_event_operation_download",
        "create_event_operation_set_state",
        "create_event_operation_call_api",
        "create_event_operation_call_javascript",
        "create_event_operation_call_property",
        "create_event_operation_submit_form",
        "create_event_operation_set_form_field",
        "create_event_operation_clear_form_field",
        "create_event_operation_validate_form",
        "create_event_operation_condition",
        "create_event_operation_print",
        "create_event_operation_app_store",
        "update_event_operation",
        "delete_event_operation",
        "sync_event_operation",
        "set_event_operation_input_static",
        "set_event_operation_input_program_assistant",
        "set_event_operation_input_from_state",
        "set_event_operation_input_from_property",
        "set_event_operation_input_from_api",
        "set_event_operation_input_from_form",
        "set_event_operation_input_from_app_store",
    }
)

_CONDITION_READ = frozenset(
    {
        "get_condition_contract",
        "build_condition_var",
        "get_condition_field",
        "get_element_condition_json",
    }
)
_CONDITION_WRITE = frozenset(
    {
        "create_condition_field_from_state",
        "create_condition_field_from_property",
        "create_condition_field_from_api",
        "create_condition_field_from_form",
        "create_condition_field_from_program_assistant",
        "create_condition_field_from_app_store",
        "delete_condition_field",
        "set_element_condition_json",
        "clear_element_condition_json",
    }
)

# app-store-server (/app-store) — Public Data (داده عمومی)
_APP_STORE_READ = frozenset(
    {
        "list_app_stores",
        "get_app_store",
        "list_app_store_properties",
        "get_app_store_property",
        "list_app_store_methods",
        "get_app_store_method",
    }
)
_APP_STORE_WRITE = frozenset(
    {
        "create_app_store",
        "update_app_store",
        "update_app_store_code",
        "delete_app_store",
        "create_app_store_property",
        "update_app_store_property",
        "delete_app_store_property",
        "create_app_store_method",
        "update_app_store_method",
        "delete_app_store_method",
    }
)

# design-system-server (/design-system) — theme palette + element variants
_DESIGN_SYSTEM_READ = frozenset(
    {
        "list_design_systems",
        "get_design_system",
        "list_design_system_colors",
        "get_design_system_color",
        "list_design_system_components",
        "get_design_system_component",
        "get_design_system_control_type_static_attrs",
    }
)
_DESIGN_SYSTEM_WRITE = frozenset(
    {
        "create_design_system",
        "update_design_system",
        "delete_design_system",
        "create_design_system_color",
        "update_design_system_color",
        "delete_design_system_color",
        "create_design_system_component",
        "update_design_system_component",
        "update_design_system_component_style",
        "update_design_system_component_attrs",
        "delete_design_system_component",
        "set_default_design_system_component",
    }
)

# knowledge-server — static registry KG + RAG
_KNOWLEDGE_STATIC = frozenset(
    {
        "search_element_types",
        "get_element_registry_index_status",
        "get_registry_graph_status",
        "get_element_type_relationships",
        "find_compatible_children",
        "find_compatible_parents",
        "can_place_element",
        "validate_element_tree_plan",
    }
)

# knowledge-server — component instance KG
_KNOWLEDGE_COMPONENT = frozenset(
    {
        "sync_component_graph",
        "get_component_graph_summary",
        "get_component_tree_overview",
        "get_element_tree_overview",
        "find_component_elements",
        "get_element_subgraph",
        "impact_analysis",
        "invalidate_component_graph_cache",
        "export_component_graph_diagram",
        "get_knowledge_graph_session_info",
    }
)

# knowledge-server — app catalog KG
_KNOWLEDGE_APP = frozenset(
    {
        "sync_app_graph",
        "get_app_graph_summary",
        "find_app_components",
        "find_app_pages",
        "impact_delete_component_preview",
        "invalidate_app_graph_cache",
        "export_app_graph_diagram",
        "get_knowledge_graph_session_info",
    }
)

_KNOWLEDGE_ADMIN = frozenset({"rebuild_element_registry_index"})

# figma-server (/figma) — Figma REST read + Studio convertor insert
_FIGMA_READ = frozenset(
    {
        "whoami",
        "get_metadata",
        "get_design_context",
        "get_variable_defs",
        "get_image",
        "get_screenshot",
        "download_assets",
        "validate_figma_ui",
        "get_figma_ui",
    }
)

_FIGMA_WRITE = frozenset({"create_elements_from_figma"})

# component-catalog-server (/component-catalog) — pages, layouts, component catalog
_CATALOG_READ = frozenset(
    {
        "list_pages",
        "get_page",
        "list_layouts",
        "get_layout",
        "list_components",
        "resolve_component",
    }
)

_CATALOG_WRITE = frozenset(
    {
        "create_page",
        "update_page",
        "delete_page",
        "create_layout",
        "update_layout",
        "delete_layout",
        "create_component",
        "delete_component",
    }
)

# app-server (/app) — application (App) entity lifecycle
_APP_READ = frozenset(
    {
        "list_apps",
        "get_app",
        "get_app_setting",
    }
)

_APP_WRITE = frozenset(
    {
        "create_app",
        "update_app",
        "update_app_setting",
        "update_app_default_page",
    }
)

# api-server (/api) — backend API service + operation group lifecycle
_API_READ = frozenset(
    {
        "list_apis",
        "get_api",
        "get_api_parameter_list",
        "get_api_parameter",
        "list_operation_groups",
    }
)

_API_WRITE = frozenset(
    {
        "create_api",
        "update_api",
        "delete_api",
        "import_swagger",
        "create_api_parameter",
        "update_api_parameter",
        "delete_api_parameter",
        "create_operation_group",
        "update_operation_group",
        "delete_operation_group",
    }
)

# Component Design may read designSystemGuid on the parent app; no app mutations.
_COMPONENT_DESIGN_APP_READ = frozenset({"get_app_setting"})

COMPONENT_DESIGN_UI_TOOLS = (
    _UPLOAD_READ
    | _ELEMENT_READ
    | _COMPONENT_READ
    | _API_READ
    | _EVENT_READ
    | _CONDITION_READ
    | _KNOWLEDGE_STATIC
    | _KNOWLEDGE_COMPONENT
    | _FIGMA_READ
    | _CATALOG_READ
    | _APP_STORE_READ
    | _DESIGN_SYSTEM_READ
    | _COMPONENT_DESIGN_APP_READ
)

COMPONENT_DESIGN_ELEMENT_TOOLS = (
    _UPLOAD_READ
    | _ELEMENT_READ
    | _ELEMENT_WRITE
    | _COMPONENT_READ
    | _COMPONENT_WRITE
    | _API_READ
    | _EVENT_READ
    | _EVENT_WRITE
    | _CONDITION_READ
    | _CONDITION_WRITE
    | _KNOWLEDGE_STATIC
    | _KNOWLEDGE_COMPONENT
    | _FIGMA_READ
    | _FIGMA_WRITE
    | _CATALOG_READ
    | _APP_STORE_READ
    | _APP_STORE_WRITE
    | _DESIGN_SYSTEM_READ
    | _COMPONENT_DESIGN_APP_READ
)

COMPONENT_CREATE_UI_TOOLS = (
    _UPLOAD_READ | _CATALOG_READ | _KNOWLEDGE_STATIC | _KNOWLEDGE_APP | _FIGMA_READ
)

COMPONENT_CREATE_ELEMENT_TOOLS = (
    _UPLOAD_READ | _CATALOG_READ | _CATALOG_WRITE | _KNOWLEDGE_STATIC | _KNOWLEDGE_APP | _FIGMA_READ
)

COMPONENT_CODE_TOOLS = (
    _UPLOAD_READ
    | _COMPONENT_CODE_READ
    | _COMPONENT_CODE_WRITE
    | _COMPONENT_READ
    | _COMPONENT_WRITE
    | _API_READ
)

APP_UI_TOOLS = _UPLOAD_READ | _APP_READ

APP_ELEMENT_TOOLS = _UPLOAD_READ | _APP_READ | _APP_WRITE

DESIGN_SYSTEM_UI_TOOLS = _UPLOAD_READ | _DESIGN_SYSTEM_READ | _APP_READ

DESIGN_SYSTEM_ELEMENT_TOOLS = (
    _UPLOAD_READ
    | _DESIGN_SYSTEM_READ
    | _DESIGN_SYSTEM_WRITE
    | _APP_READ
    | frozenset({"update_app_setting"})
)

API_UI_TOOLS = _UPLOAD_READ | _API_READ

API_ELEMENT_TOOLS = _UPLOAD_READ | _API_READ | _API_WRITE

# project-server (/project) — workspace project lifecycle (WorkspaceTools)
_PROJECT_READ = frozenset(
    {
        "get_project_list",
        "get_project",
    }
)

_PROJECT_WRITE = frozenset(
    {
        "create_project",
        "update_project",
    }
)

# product-server (/product) — KCS product lifecycle (KcsTools)
_PRODUCT_READ = frozenset(
    {
        "get_product_list",
        "get_product",
    }
)

_PRODUCT_WRITE = frozenset(
    {
        "create_product",
        "update_product",
        "delete_product",
    }
)

PROJECT_UI_TOOLS = _UPLOAD_READ | _PROJECT_READ

PROJECT_ELEMENT_TOOLS = _UPLOAD_READ | _PROJECT_READ | _PROJECT_WRITE

PRODUCT_UI_TOOLS = _UPLOAD_READ | _PRODUCT_READ

PRODUCT_ELEMENT_TOOLS = _UPLOAD_READ | _PRODUCT_READ | _PRODUCT_WRITE

# microservice-server (/microservice) — EntityDesigner microservice lifecycle
_MICROSERVICE_READ = frozenset(
    {
        "microservice_list",
        "microservice_get",
        "microservice_prefix_get",
        "microservice_exportDocumentation",
    }
)

_MICROSERVICE_WRITE = frozenset(
    {
        "microservice_create",
        "microservice_update",
        "microservice_delete",
    }
)

# bounded-context-server (/bounded-context)
_BOUNDED_CONTEXT_READ = frozenset(
    {
        "list_bounded_contexts",
        "get_bounded_context",
    }
)

_BOUNDED_CONTEXT_WRITE = frozenset(
    {
        "create_bounded_context",
        "update_bounded_context",
        "delete_bounded_context",
    }
)

# entity-server (/entity)
_ENTITY_READ = frozenset(
    {
        "list_entities",
        "get_entity",
        "list_entity_properties",
        "get_entity_property",
        "list_entity_property_limitations",
        "list_available_entity_property_limitations",
        "get_entity_property_limitation",
    }
)

_ENTITY_WRITE = frozenset(
    {
        "create_entity",
        "update_entity",
        "delete_entity",
        "create_entity_property",
        "update_entity_property",
        "delete_entity_property",
        "create_entity_property_limitation",
        "update_entity_property_limitation",
        "delete_entity_property_limitation",
    }
)

# api-group-server (/api-group)
_API_GROUP_READ = frozenset(
    {
        "list_api_groups",
        "get_api_group",
    }
)

_API_GROUP_WRITE = frozenset(
    {
        "create_api_group",
        "update_api_group",
        "delete_api_group",
    }
)

# application-service-server (/application-service)
_APPLICATION_SERVICE_READ = frozenset(
    {
        "list_application_services",
        "get_application_service",
        "list_system_application_services",
        "get_system_application_service",
        "get_system_data_transfer_object",
        "list_enums",
        "get_enum",
        "list_enum_items",
        "list_system_enums",
        "get_system_enum",
        "list_system_enum_items",
        "get_system_enum_item",
        "list_application_service_element_types",
        "get_application_service_element_type",
        "get_application_service_graph",
        "list_application_service_elements",
        "get_application_service_element",
        "list_application_service_element_references",
        "inspect_application_service_element_values",
        "list_application_service_element_value_common_constants",
        "list_variable_assignments",
        "get_variable_assignment",
        "list_application_service_dto_properties",
        "get_application_service_dto_property",
    }
)

_APPLICATION_SERVICE_LIFECYCLE_WRITE = frozenset(
    {
        "create_entity_based_application_service",
        "create_custom_application_service",
        "update_application_service",
        "delete_application_service",
    }
)

_APPLICATION_SERVICE_DESIGN_WRITE = frozenset(
    {
        "update_application_service",
        "create_enum",
        "update_enum",
        "add_enum_item",
        "update_enum_item",
        "delete_enum_item",
        "delete_enum",
        "create_application_service_element",
        "configure_application_service_element",
        "move_application_service_element",
        "clone_application_service_elements",
        "delete_application_service_element",
        "create_variable_assignment",
        "create_constant_variable_assignment",
        "update_variable_assignment",
        "delete_variable_assignment",
        "set_application_service_condition",
        "configure_application_service_element_values",
        "sync_application_service_output_values",
        "create_application_service_dto_property",
        "update_application_service_dto_property",
        "delete_application_service_dto_property",
        "add_system_application_service_call",
        "add_list_system_entity_call",
    }
)

MICROSERVICE_UI_TOOLS = _UPLOAD_READ | _MICROSERVICE_READ

MICROSERVICE_ELEMENT_TOOLS = _UPLOAD_READ | _MICROSERVICE_READ | _MICROSERVICE_WRITE

BOUNDED_CONTEXT_UI_TOOLS = _UPLOAD_READ | _BOUNDED_CONTEXT_READ

BOUNDED_CONTEXT_ELEMENT_TOOLS = (
    _UPLOAD_READ | _BOUNDED_CONTEXT_READ | _BOUNDED_CONTEXT_WRITE
)

ENTITY_UI_TOOLS = _UPLOAD_READ | _ENTITY_READ

ENTITY_ELEMENT_TOOLS = _UPLOAD_READ | _ENTITY_READ | _ENTITY_WRITE

API_GROUP_UI_TOOLS = _UPLOAD_READ | _API_GROUP_READ

API_GROUP_ELEMENT_TOOLS = _UPLOAD_READ | _API_GROUP_READ | _API_GROUP_WRITE

APPLICATION_SERVICE_CREATE_UI_TOOLS = _UPLOAD_READ | _APPLICATION_SERVICE_READ

APPLICATION_SERVICE_CREATE_ELEMENT_TOOLS = (
    _UPLOAD_READ | _APPLICATION_SERVICE_READ | _APPLICATION_SERVICE_LIFECYCLE_WRITE
)

APPLICATION_SERVICE_DESIGN_UI_TOOLS = _UPLOAD_READ | _APPLICATION_SERVICE_READ

APPLICATION_SERVICE_DESIGN_ELEMENT_TOOLS = (
    _UPLOAD_READ | _APPLICATION_SERVICE_READ | _APPLICATION_SERVICE_DESIGN_WRITE
)

# workflow-server (/workflow) — WorkDesigner process (فرایند)
_WORKFLOW_WRITE = frozenset(
    {
        "create_workflow",
        "import_workflow_bpmn",
        "import_new_workflow_bpmn",
    }
)

# case-type-server (/case-type) — WorkDesigner case/file (پرونده)
_CASE_TYPE_WRITE = frozenset(
    {
        "create_case_type",
        "import_case_type_cmmn",
    }
)

WORKFLOW_UI_TOOLS = _UPLOAD_READ

WORKFLOW_ELEMENT_TOOLS = _UPLOAD_READ | _WORKFLOW_WRITE

CASE_TYPE_UI_TOOLS = _UPLOAD_READ

CASE_TYPE_ELEMENT_TOOLS = _UPLOAD_READ | _CASE_TYPE_WRITE

#######################
PUBLIC_DATA_UI_TOOLS = _UPLOAD_READ | _APP_STORE_READ

PUBLIC_DATA_ELEMENT_TOOLS = _UPLOAD_READ | _APP_STORE_READ | _APP_STORE_WRITE
#######################

_TOOL_SETS: dict[settings.AgentKind, frozenset[str]] = {
    "component_design_ui": COMPONENT_DESIGN_UI_TOOLS,
    "component_design_element": COMPONENT_DESIGN_ELEMENT_TOOLS,
    "component_code": COMPONENT_CODE_TOOLS,
    "component_create_ui": COMPONENT_CREATE_UI_TOOLS,
    "component_create_element": COMPONENT_CREATE_ELEMENT_TOOLS,
    "project_ui": PROJECT_UI_TOOLS,
    "project_element": PROJECT_ELEMENT_TOOLS,
    "product_ui": PRODUCT_UI_TOOLS,
    "product_element": PRODUCT_ELEMENT_TOOLS,
    "app_ui": APP_UI_TOOLS,
    "app_element": APP_ELEMENT_TOOLS,
    "design_system_ui": DESIGN_SYSTEM_UI_TOOLS,
    "design_system_element": DESIGN_SYSTEM_ELEMENT_TOOLS,
    "api_ui": API_UI_TOOLS,
    "api_element": API_ELEMENT_TOOLS,
    "microservice_ui": MICROSERVICE_UI_TOOLS,
    "microservice_element": MICROSERVICE_ELEMENT_TOOLS,
    "bounded_context_ui": BOUNDED_CONTEXT_UI_TOOLS,
    "bounded_context_element": BOUNDED_CONTEXT_ELEMENT_TOOLS,
    "entity_ui": ENTITY_UI_TOOLS,
    "entity_element": ENTITY_ELEMENT_TOOLS,
    "api_group_ui": API_GROUP_UI_TOOLS,
    "api_group_element": API_GROUP_ELEMENT_TOOLS,
    "application_service_create_ui": APPLICATION_SERVICE_CREATE_UI_TOOLS,
    "application_service_create_element": APPLICATION_SERVICE_CREATE_ELEMENT_TOOLS,
    "application_service_design_ui": APPLICATION_SERVICE_DESIGN_UI_TOOLS,
    "application_service_design_element": APPLICATION_SERVICE_DESIGN_ELEMENT_TOOLS,
    "workflow_ui": WORKFLOW_UI_TOOLS,
    "workflow_element": WORKFLOW_ELEMENT_TOOLS,
    "case_type_ui": CASE_TYPE_UI_TOOLS,
    "case_type_element": CASE_TYPE_ELEMENT_TOOLS,
    ############################
    "public_data_ui": PUBLIC_DATA_UI_TOOLS,
    "public_data_element": PUBLIC_DATA_ELEMENT_TOOLS,
    ############################
}


def allowed_tools_for(kind: settings.AgentKind) -> frozenset[str]:
    return _TOOL_SETS[kind]


def _tool_name(tool: Any) -> str:
    name = getattr(tool, "name", None)
    if name:
        return str(name)
    if isinstance(tool, dict):
        return str(tool.get("name", ""))
    return ""


_WRITE_NAME_PREFIXES = (
    "create_",
    "update_",
    "delete_",
    "set_",
    "add_",
    "remove_",
    "attach_",
    "detach_",
    "import_",
    "upsert_",
)


def _is_write_tool_name(name: str) -> bool:
    return name.startswith(_WRITE_NAME_PREFIXES)


def _read_only_allowed(kind: settings.AgentKind) -> frozenset[str]:
    """Map mutation-capable kinds to a read-only allowlist for plan/ask."""
    if kind.endswith("_element"):
        ui_kind = kind[: -len("_element")] + "_ui"
        if ui_kind in _TOOL_SETS:
            return _TOOL_SETS[ui_kind]  # type: ignore[index]
    if kind == "component_code":
        return (
            _UPLOAD_READ
            | _COMPONENT_CODE_READ
            | _COMPONENT_READ
            | _API_READ
        )
    return allowed_tools_for(kind)


def filter_tools(
    tools: list[Any],
    kind: settings.AgentKind,
    *,
    behavior_mode: str = "agent",
) -> list[Any]:
    from core.behavior_mode import allows_mutations, normalize_behavior_mode

    mode = normalize_behavior_mode(behavior_mode)
    allowed = allowed_tools_for(kind)
    if not allows_mutations(mode):
        allowed = _read_only_allowed(kind)
        allowed = frozenset(n for n in allowed if not _is_write_tool_name(n))
    filtered = [t for t in tools if _tool_name(t) in allowed]
    if not filtered:
        raise RuntimeError(
            f"No MCP tools left after policy filter for agent kind={kind!r} mode={mode!r}"
        )
    return filtered
