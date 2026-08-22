"""
تنظیمات AiEngine — env فقط برای secrets و آدرس‌های محیط.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

from dotenv import load_dotenv

from core.studio_routes import resolve_internal_gateway_url

PROJECT_ROOT = Path(__file__).resolve().parent
CONTEXTS_DIR = PROJECT_ROOT / "context"

load_dotenv(PROJECT_ROOT / ".env")

# --- دیتابیس ---
DEFAULT_DATABASE_URL = "postgresql://postgres:123456@192.168.46.11:5432/appdb"
DATABASE_URL = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
DB_POOL_MIN_SIZE = 1
DB_POOL_MAX_SIZE = 10

# --- LLM gateway ---
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://ai-gateway.mohaymen.ir/v1")
LLM_API_KEY = os.getenv("LLM_API_KEY", "sk-y6HUvfX2CXeWfqITeYEmbg")
LLM_MODEL = os.getenv("LLM_MODEL", "minimax/minimax-m2.5")
LLM_TEMPERATURE = 0.8

# --- MCP (AppBuilderTools — python main.py) ---
MCP_TRANSPORT = "streamable_http"
MCP_FORWARD_HEADERS: tuple[str, ...] = (
    "branch-id",
    "resource-ref-id",
    "resource-type",
    "Cookie",
    "x-figma-url",
    "x-figma-token",
)

# Consul studio.routes Internal gateway first; FRONT_INTERNAL_GATEWAY_URL is fallback.
FRONT_INTERNAL_GATEWAY_URL = resolve_internal_gateway_url(PROJECT_ROOT)
if FRONT_INTERNAL_GATEWAY_URL:
    MCP_BASE_URL = f"{FRONT_INTERNAL_GATEWAY_URL}/AppBuilderTools"
    WORKSPACE_MCP_BASE_URL = f"{FRONT_INTERNAL_GATEWAY_URL}/WorkspaceTools"
    KCS_MCP_BASE_URL = f"{FRONT_INTERNAL_GATEWAY_URL}/KcsTools"
    MICROSERVICE_MCP_BASE_URL = f"{FRONT_INTERNAL_GATEWAY_URL}/MicroserviceTools"
    WORK_DESIGNER_MCP_BASE_URL = f"{FRONT_INTERNAL_GATEWAY_URL}/WorkDesignerTools"
else:
    MCP_BASE_URL = os.getenv("MCP_BASE_URL").rstrip("/")
    WORKSPACE_MCP_BASE_URL = os.getenv("WORKSPACE_MCP_BASE_URL").rstrip("/")
    KCS_MCP_BASE_URL = os.getenv("KCS_MCP_BASE_URL").rstrip("/")
    MICROSERVICE_MCP_BASE_URL = os.getenv("MICROSERVICE_MCP_BASE_URL").rstrip("/")
    WORK_DESIGNER_MCP_BASE_URL = os.getenv("WORK_DESIGNER_MCP_BASE_URL").rstrip("/")

# Upload service — read user-uploaded files by session id (all agents)
UPLOAD_MCP_SERVER: tuple[str, str] = ("upload-server", f"{MCP_BASE_URL}/upload/mcp")


def _with_upload(servers: list[tuple[str, str]]) -> list[tuple[str, str]]:
    return [*servers, UPLOAD_MCP_SERVER]


# Component-design agents (one existing component): element + component + event + knowledge (RAG) + figma
# catalog read-only: list/get pages, layouts, components (e.g. embed targets)
COMPONENT_DESIGN_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        ("element-server", f"{MCP_BASE_URL}/element/mcp"),
        ("component-server", f"{MCP_BASE_URL}/component/mcp"),
        ("event-server", f"{MCP_BASE_URL}/event/mcp"),
        ("condition-server", f"{MCP_BASE_URL}/condition/mcp"),
        ("knowledge-server", f"{MCP_BASE_URL}/knowledge/mcp"),
        ("figma-server", f"{MCP_BASE_URL}/figma/mcp"),
        ("api-server", f"{MCP_BASE_URL}/api/mcp"),
        ("component-catalog-server", f"{MCP_BASE_URL}/component-catalog/mcp"),
        ("app-store-server", f"{MCP_BASE_URL}/app-store/mcp"),
        ("design-system-server", f"{MCP_BASE_URL}/design-system/mcp"),
        ("app-server", f"{MCP_BASE_URL}/app/mcp"),
    ]
)

# Custom-code components: source + component metadata (properties, states)
COMPONENT_CODE_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        ("component-code-server", f"{MCP_BASE_URL}/component-code/mcp"),
        ("component-server", f"{MCP_BASE_URL}/component/mcp"),
        ("api-server", f"{MCP_BASE_URL}/api/mcp"),
    ]
)

# Component-create agents: pages, layouts, component catalog + knowledge (app KG) + figma
COMPONENT_CREATE_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        ("component-catalog-server", f"{MCP_BASE_URL}/component-catalog/mcp"),
        ("knowledge-server", f"{MCP_BASE_URL}/knowledge/mcp"),
        ("figma-server", f"{MCP_BASE_URL}/figma/mcp"),
    ]
)

# App-scoped agents: application (App) entity lifecycle
APP_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        ("app-server", f"{MCP_BASE_URL}/app/mcp"),
    ]
)

# Design System agents: theme palette + element variants (+ app link)
DESIGN_SYSTEM_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        ("design-system-server", f"{MCP_BASE_URL}/design-system/mcp"),
        ("app-server", f"{MCP_BASE_URL}/app/mcp"),
    ]
)

# API-scoped agents: backend API lifecycle + swagger import
API_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        ("api-server", f"{MCP_BASE_URL}/api/mcp"),
    ]
)

# Project-scoped agents: workspace project entity lifecycle (WorkspaceTools)
PROJECT_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        ("project-server", f"{WORKSPACE_MCP_BASE_URL}/project/mcp"),
    ]
)

#######################################

# Public Data (App Store) scoped agents
PUBLIC_DATA_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        ("app-store-server", f"{MCP_BASE_URL}/app-store/mcp"),
    ]
)

#######################################                   

# Product-scoped agents: KCS product entity lifecycle (KcsTools)
PRODUCT_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        ("product-server", f"{KCS_MCP_BASE_URL}/product/mcp"),
    ]
)

# Microservice-scoped agents: EntityDesigner microservice lifecycle (MicroserviceTools)
MICROSERVICE_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        ("microservice-server", f"{MICROSERVICE_MCP_BASE_URL}/microservice/mcp"),
    ]
)

BOUNDED_CONTEXT_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        ("bounded-context-server", f"{MICROSERVICE_MCP_BASE_URL}/bounded-context/mcp"),
    ]
)

ENTITY_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        ("entity-server", f"{MICROSERVICE_MCP_BASE_URL}/entity/mcp"),
    ]
)

API_GROUP_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        ("api-group-server", f"{MICROSERVICE_MCP_BASE_URL}/api-group/mcp"),
    ]
)

APPLICATION_SERVICE_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        (
            "application-service-server",
            f"{MICROSERVICE_MCP_BASE_URL}/application-service/mcp",
        ),
    ]
)

# WorkDesigner-scoped agents: workflow (فرایند) + case type (پرونده)
WORKFLOW_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        ("workflow-server", f"{WORK_DESIGNER_MCP_BASE_URL}/workflow/mcp"),
    ]
)

CASE_TYPE_MCP_SERVERS: list[tuple[str, str]] = _with_upload(
    [
        ("case-type-server", f"{WORK_DESIGNER_MCP_BASE_URL}/case-type/mcp"),
    ]
)

# --- API ---
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8080"))
API_PREFIX = "/front"

# --- Agent runtime ---
AGENT_DEBUG = False
# LangGraph supersteps (model node + tools node each count). Roughly 2–3 steps per
# tool round-trip. 100 ≈ 35–50 tool rounds: enough for normal design, stops runaway
# loops (was 200_000 ≈ unlimited). Heavy runs: set AGENT_RECURSION_LIMIT=150–200.
AGENT_RECURSION_LIMIT = int(os.getenv("AGENT_RECURSION_LIMIT", "100"))

AgentKind = Literal[
    "component_design_ui",
    "component_design_element",
    "component_code",
    "component_create_ui",
    "component_create_element",
    "project_ui",
    "project_element",
    "product_ui",
    "product_element",
    "app_ui",
    "app_element",
    "design_system_ui",
    "design_system_element",
    "api_ui",
    "api_element",
    "microservice_ui",
    "microservice_element",
    "bounded_context_ui",
    "bounded_context_element",
    "entity_ui",
    "entity_element",
    "api_group_ui",
    "api_group_element",
    "application_service_create_ui",
    "application_service_create_element",
    "application_service_design_ui",
    "application_service_design_element",
    "workflow_ui",
    "workflow_element",
    "case_type_ui",
    "case_type_element",
    ####################
    "public_data_ui",
    "public_data_element",
    ####################
]


def build_mcp_config(servers: list[tuple[str, str]]) -> dict[str, Any]:
    config: dict[str, Any] = {}
    for name, url in servers:
        config[name] = {
            "transport": MCP_TRANSPORT,
            "url": url,
            "headers": {},
        }
    return config


def mcp_servers_for(kind: AgentKind) -> list[tuple[str, str]]:
    if kind in ("api_ui", "api_element"):
        return API_MCP_SERVERS
    if kind in ("app_ui", "app_element"):
        return APP_MCP_SERVERS
    if kind in ("design_system_ui", "design_system_element"):
        return DESIGN_SYSTEM_MCP_SERVERS
    if kind in ("product_ui", "product_element"):
        return PRODUCT_MCP_SERVERS
    if kind in ("project_ui", "project_element"):
        return PROJECT_MCP_SERVERS
    #########################
    if kind in ("public_data_ui", "public_data_element"):
        return PUBLIC_DATA_MCP_SERVERS
    ########################
    if kind in ("microservice_ui", "microservice_element"):
        return MICROSERVICE_MCP_SERVERS
    if kind in ("bounded_context_ui", "bounded_context_element"):
        return BOUNDED_CONTEXT_MCP_SERVERS
    if kind in ("entity_ui", "entity_element"):
        return ENTITY_MCP_SERVERS
    if kind in ("api_group_ui", "api_group_element"):
        return API_GROUP_MCP_SERVERS
    if kind in (
        "application_service_create_ui",
        "application_service_create_element",
        "application_service_design_ui",
        "application_service_design_element",
    ):
        return APPLICATION_SERVICE_MCP_SERVERS
    if kind in ("workflow_ui", "workflow_element"):
        return WORKFLOW_MCP_SERVERS
    if kind in ("case_type_ui", "case_type_element"):
        return CASE_TYPE_MCP_SERVERS
    if kind in ("component_create_ui", "component_create_element"):
        return COMPONENT_CREATE_MCP_SERVERS
    if kind == "component_code":
        return COMPONENT_CODE_MCP_SERVERS
    return COMPONENT_DESIGN_MCP_SERVERS


def resolve_path(path: str | Path) -> Path:
    p = Path(path)
    if p.is_absolute():
        return p
    return (PROJECT_ROOT / p).resolve()


# --- Logging ---
LOG_DIR = resolve_path("./logs")
LOG_RUNS_DIR = LOG_DIR / "runs"
AGENT_LOG_FILE = "agent.log"
AGENT_LOG_TO_FILE = True
AGENT_LOG_PER_RUN = True
AGENT_LOG_MAX_RUN_FILES = 100
AGENT_LOG_ROTATE_BYTES = 2 * 1024 * 1024
AGENT_LOG_ROTATE_BACKUPS = 3
AGENT_LOG_PROMPT_PREVIEW = 500
AGENT_LOG_RESPONSE_PREVIEW = 800
AGENT_LOG_MSG_PREVIEW = 120
AGENT_LOG_TOOL_PREVIEW = 120
AGENT_LOG_TRACE = True
AGENT_LOG_TRACE_SUFFIX = ".trace.log"
AGENT_LOG_TRACE_MAX_CHARS = 8000
AGENT_LOG_TRACE_LIST_ITEMS = 12
