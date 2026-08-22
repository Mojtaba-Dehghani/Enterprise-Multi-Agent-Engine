"""
تنظیمات متمرکز MicroserviceTools — همه از env / .env.
"""

from __future__ import annotations

import os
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


# --- MCP upstream (EntityDesigner / internal gateway) ---
# Consul studio.routes Internal gateway first; FRONT_INTERNAL_GATEWAY_URL is fallback.
_INTERNAL_GATEWAY_URL = resolve_internal_gateway_url(PROJECT_ROOT)

ENTITY_DESIGNER_MCP_URL = os.getenv(
    "ENTITY_DESIGNER_MCP_URL",
    f"{_INTERNAL_GATEWAY_URL}/entitydesigner/mcp/sse",
)

MCP_CLIENT_TRANSPORT = "sse"
MCP_CLIENT_SERVER_NAME = "upstream"
UPSTREAM_FORWARD_HEADERS: tuple[str, ...] = (
    "branch-id",
    "resource-ref-id",
    "resource-type",
    "Cookie",
)

# Upstream call-stream logging → logs/upstream/{tool_call_id}.json
UPSTREAM_CALL_LOG_ENABLED = True
UPSTREAM_CALL_LOG_DIR = resolve_path("logs/upstream")

# --- Unified MCP HTTP server (main.py) ---
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8084"))
MCP_PREFIX = "/internal"

# --- MCP mount paths ---
MICROSERVICE_MCP_DISPLAY_NAME = "microservice-server"
MICROSERVICE_MCP_MOUNT_PATH = "/microservice"

BOUNDED_CONTEXT_MCP_DISPLAY_NAME = "bounded-context-server"
BOUNDED_CONTEXT_MCP_MOUNT_PATH = "/bounded-context"

ENTITY_MCP_DISPLAY_NAME = "entity-server"
ENTITY_MCP_MOUNT_PATH = "/entity"

API_GROUP_MCP_DISPLAY_NAME = "api-group-server"
API_GROUP_MCP_MOUNT_PATH = "/api-group"

APPLICATION_SERVICE_MCP_DISPLAY_NAME = "application-service-server"
APPLICATION_SERVICE_MCP_MOUNT_PATH = "/application-service"


def mcp_endpoint_url(
    mount_path: str,
    *,
    host: str | None = None,
    port: int | None = None,
) -> str:
    base_host = host or HOST
    base_port = port if port is not None else PORT
    normalized = mount_path.rstrip("/") or "/"
    return f"http://{base_host}:{base_port}{MCP_PREFIX}{normalized}/mcp"
