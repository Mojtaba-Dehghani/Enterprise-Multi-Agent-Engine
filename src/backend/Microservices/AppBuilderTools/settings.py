"""
تنظیمات متمرکز AppBuilderTools — همه از env / .env.

برای شروع: `.env.example` را کپی کنید به `.env`.
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

from core.studio_routes import resolve_internal_gateway_url

PROJECT_ROOT = Path(__file__).resolve().parent

load_dotenv(PROJECT_ROOT / ".env")


def resolve_path(path: str | Path) -> Path:
    p = Path(path)
    if p.is_absolute():
        return p
    return (PROJECT_ROOT / p).resolve()


# --- MCP upstream (AppBuilder Studio / internal backend) ---
# Consul studio.routes Internal gateway first; FRONT_INTERNAL_GATEWAY_URL is fallback.
_INTERNAL_GATEWAY_URL = resolve_internal_gateway_url(PROJECT_ROOT)

USERINTERFACE_MCP_URL = _INTERNAL_GATEWAY_URL + "/userinterface/mcp/sse"
UPLOAD_INTERNAL_URL = _INTERNAL_GATEWAY_URL + "/upload"

# Internal controller route that returns a temp/session file's bytes
# (ServiceResponse<byte[]>). Final URL: {UPLOAD_INTERNAL_URL}/{path}/{sessionId}.
UPLOAD_GET_FILE_TEMP_PATH = "api/v1/session/getfiletemp"
UPLOAD_HTTP_TIMEOUT = float("30")

# client config for MultiServerMCPClient → upstream (must match USERINTERFACE_MCP_URL transport)
MCP_CLIENT_TRANSPORT = "sse"
MCP_CLIENT_SERVER_NAME = "upstream"
UPSTREAM_FORWARD_HEADERS: tuple[str, ...] = ("branch-id", "resource-ref-id", "resource-type", "Cookie")

# Upstream call-stream logging (full input / headers / output → logs/upstream/{id}.json)
# Set UPSTREAM_CALL_LOG_ENABLED=False to disable. Logs may contain Cookie / auth secrets.
UPSTREAM_CALL_LOG_ENABLED = True
UPSTREAM_CALL_LOG_DIR = resolve_path("logs/upstream")

# --- Unified MCP HTTP server (main.py — همه mountها روی یک پورت) ---
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8081"))
MCP_PREFIX = "/internal"

# --- MCP mount paths (see servers/*.py) ---
ELEMENT_MCP_DISPLAY_NAME = "element-server"
ELEMENT_MCP_MOUNT_PATH = "/element"

COMPONENT_MCP_DISPLAY_NAME = "component-server"
COMPONENT_MCP_MOUNT_PATH = "/component"

COMPONENT_CODE_MCP_DISPLAY_NAME = "component-code-server"
COMPONENT_CODE_MCP_MOUNT_PATH = "/component-code"

COMPONENT_CATALOG_MCP_DISPLAY_NAME = "component-catalog-server"
COMPONENT_CATALOG_MCP_MOUNT_PATH = "/component-catalog"

APP_MCP_DISPLAY_NAME = "app-server"
APP_MCP_MOUNT_PATH = "/app"

APP_STORE_MCP_DISPLAY_NAME = "app-store-server"
APP_STORE_MCP_MOUNT_PATH = "/app-store"

DESIGN_SYSTEM_MCP_DISPLAY_NAME = "design-system-server"
DESIGN_SYSTEM_MCP_MOUNT_PATH = "/design-system"

REMOTE_API_MCP_DISPLAY_NAME = "api-server"
REMOTE_API_MCP_MOUNT_PATH = "/api"

EVENT_MCP_DISPLAY_NAME = "event-server"
EVENT_MCP_MOUNT_PATH = "/event"

CONDITION_MCP_DISPLAY_NAME = "condition-server"
CONDITION_MCP_MOUNT_PATH = "/condition"

KNOWLEDGE_MCP_DISPLAY_NAME = "knowledge-server"
KNOWLEDGE_MCP_MOUNT_PATH = "/knowledge"

FIGMA_MCP_DISPLAY_NAME = "figma-server"
FIGMA_MCP_MOUNT_PATH = "/figma"

UPLOAD_MCP_DISPLAY_NAME = "upload-server"
UPLOAD_MCP_MOUNT_PATH = "/upload"


FIGMA_API_BASE_URL = "https://api.figma.com"
FIGMA_TOKEN_SCHEME = "x-figma-token"
FIGMA_HTTP_TIMEOUT = float("30")


def mcp_endpoint_url(
    mount_path: str,
    *,
    host: str | None = None,
    port: int | None = None,
) -> str:
    """Full MCP client URL for a mount path."""
    base_host = host or HOST
    base_port = port if port is not None else PORT
    normalized = mount_path.rstrip("/") or "/"
    return f"http://{base_host}:{base_port}{MCP_PREFIX}{normalized}/mcp"

# --- داده ---
ELEMENTS_REGISTRY_FILE = resolve_path("data/elements_registry.json")


@lru_cache(maxsize=1)
def load_elements_registry() -> dict:
    from core.organ import merge_organ_templates_into_registry

    with open(ELEMENTS_REGISTRY_FILE, encoding="utf-8-sig") as f:
        registry = json.load(f)
    return merge_organ_templates_into_registry(registry)
