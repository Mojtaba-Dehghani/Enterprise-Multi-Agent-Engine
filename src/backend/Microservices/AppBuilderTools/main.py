"""App Builder Tools — all MCP servers on one port, different mount paths."""

from __future__ import annotations

import argparse
import contextlib
import functools
import logging
import sys
from dataclasses import dataclass

import settings
import uvicorn
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from servers.api import mcp as remote_api_mcp
from servers.app import mcp as app_mcp
from servers.app_store import mcp as app_store_mcp
from servers.component import mcp as component_mcp
from servers.component_catalog import mcp as component_catalog_mcp
from servers.component_code import mcp as component_code_mcp
from servers.condition import mcp as condition_mcp
from servers.design_system import mcp as design_system_mcp
from servers.element import mcp as element_mcp
from servers.event import mcp as event_mcp
from servers.figma import mcp as figma_mcp
from servers.knowledge import mcp as knowledge_mcp
from servers.upload import mcp as upload_mcp

__all__ = ["app", "app_create"]


def _quiet_http_client_logs() -> None:
    """Drop successful upstream httpx request lines (GET 200 / POST 202).

    Those INFO lines dominate the console during MCP proxying and are not
    useful once the call succeeds; keep WARNING+ for real failures.
    """
    for name in ("httpx", "httpcore", "mcp.client.sse", "mcp.client.streamable_http"):
        logging.getLogger(name).setLevel(logging.WARNING)
    # Generic "Processing request of type CallToolRequest" without the tool name.
    logging.getLogger("mcp.server.lowlevel.server").setLevel(logging.WARNING)


def _silence_windows_connection_reset() -> None:
    """Swallow the spurious ConnectionResetError raised by asyncio's Proactor
    transport on Windows when a peer drops an SSE/HTTP connection.

    This is a known CPython issue (bpo-39010): the error surfaces during
    connection teardown after the request already completed successfully, so it
    is safe to ignore and only clutters the logs.
    """
    if sys.platform != "win32":
        return
    from asyncio.proactor_events import _ProactorBasePipeTransport

    original = _ProactorBasePipeTransport._call_connection_lost

    @functools.wraps(original)
    def _quiet_call_connection_lost(self, exc):
        try:
            return original(self, exc)
        except ConnectionResetError:
            return None

    _ProactorBasePipeTransport._call_connection_lost = _quiet_call_connection_lost


_silence_windows_connection_reset()
_quiet_http_client_logs()

_logger = logging.getLogger("appbuilder_tools")


@dataclass(frozen=True)
class McpMountSpec:
    key: str
    label: str
    mount_path: str
    mcp: object


def _instrument_tool_call_logging(spec: McpMountSpec) -> None:
    """Log which local MCP tool was invoked (server key + tool name)."""
    manager = getattr(spec.mcp, "_tool_manager", None)
    if manager is None or getattr(manager, "_abt_tool_logging", False):
        return

    original = manager.call_tool

    async def call_tool(name, arguments, **kwargs):
        _logger.info("MCP tool call: server=%s tool=%s", spec.key, name)
        return await original(name, arguments, **kwargs)

    manager.call_tool = call_tool
    manager._abt_tool_logging = True


def _mount_specs() -> list[McpMountSpec]:
    return [
        McpMountSpec(
            key="element",
            label=settings.ELEMENT_MCP_DISPLAY_NAME,
            mount_path=settings.ELEMENT_MCP_MOUNT_PATH,
            mcp=element_mcp,
        ),
        McpMountSpec(
            key="component",
            label=settings.COMPONENT_MCP_DISPLAY_NAME,
            mount_path=settings.COMPONENT_MCP_MOUNT_PATH,
            mcp=component_mcp,
        ),
        McpMountSpec(
            key="component-code",
            label=settings.COMPONENT_CODE_MCP_DISPLAY_NAME,
            mount_path=settings.COMPONENT_CODE_MCP_MOUNT_PATH,
            mcp=component_code_mcp,
        ),
        McpMountSpec(
            key="event",
            label=settings.EVENT_MCP_DISPLAY_NAME,
            mount_path=settings.EVENT_MCP_MOUNT_PATH,
            mcp=event_mcp,
        ),
        McpMountSpec(
            key="condition",
            label=settings.CONDITION_MCP_DISPLAY_NAME,
            mount_path=settings.CONDITION_MCP_MOUNT_PATH,
            mcp=condition_mcp,
        ),
        McpMountSpec(
            key="component-catalog",
            label=settings.COMPONENT_CATALOG_MCP_DISPLAY_NAME,
            mount_path=settings.COMPONENT_CATALOG_MCP_MOUNT_PATH,
            mcp=component_catalog_mcp,
        ),
        McpMountSpec(
            key="app",
            label=settings.APP_MCP_DISPLAY_NAME,
            mount_path=settings.APP_MCP_MOUNT_PATH,
            mcp=app_mcp,
        ),
        McpMountSpec(
            key="app-store",
            label=settings.APP_STORE_MCP_DISPLAY_NAME,
            mount_path=settings.APP_STORE_MCP_MOUNT_PATH,
            mcp=app_store_mcp,
        ),
        McpMountSpec(
            key="design-system",
            label=settings.DESIGN_SYSTEM_MCP_DISPLAY_NAME,
            mount_path=settings.DESIGN_SYSTEM_MCP_MOUNT_PATH,
            mcp=design_system_mcp,
        ),
        McpMountSpec(
            key="api",
            label=settings.REMOTE_API_MCP_DISPLAY_NAME,
            mount_path=settings.REMOTE_API_MCP_MOUNT_PATH,
            mcp=remote_api_mcp,
        ),
        McpMountSpec(
            key="knowledge",
            label=settings.KNOWLEDGE_MCP_DISPLAY_NAME,
            mount_path=settings.KNOWLEDGE_MCP_MOUNT_PATH,
            mcp=knowledge_mcp,
        ),
        McpMountSpec(
            key="figma",
            label=settings.FIGMA_MCP_DISPLAY_NAME,
            mount_path=settings.FIGMA_MCP_MOUNT_PATH,
            mcp=figma_mcp,
        ),
        McpMountSpec(
            key="upload",
            label=settings.UPLOAD_MCP_DISPLAY_NAME,
            mount_path=settings.UPLOAD_MCP_MOUNT_PATH,
            mcp=upload_mcp,
        ),
    ]


def _combined_lifespan(specs: list[McpMountSpec]):
    @contextlib.asynccontextmanager
    async def lifespan(app: Starlette):
        async with contextlib.AsyncExitStack() as stack:
            for spec in specs:
                await stack.enter_async_context(spec.mcp.session_manager.run())
            yield

    return lifespan


async def root_health(_request):
    return JSONResponse({"status": "ok"})


async def get_upstream_call_log(request):
    from core.upstream_call_log import read_upstream_call_log

    call_id = request.path_params.get("call_id") or ""
    record = read_upstream_call_log(call_id)
    if record is None:
        return JSONResponse(
            {"detail": f"upstream log not found for id={call_id!r}"},
            status_code=404,
        )
    return JSONResponse(record)


def create_app(specs: list[McpMountSpec] | None = None) -> Starlette:
    mounts = specs or _mount_specs()
    for spec in mounts:
        _instrument_tool_call_logging(spec)
    inner_routes = [
        Route("/", root_health),
        Route("/health", root_health),
        Route("/upstream-logs/{call_id}", get_upstream_call_log),
        *[
            Mount(spec.mount_path, app=spec.mcp.streamable_http_app())
            for spec in mounts
        ],
    ]
    routes = inner_routes
    if settings.MCP_PREFIX:
        routes = [Mount(settings.MCP_PREFIX, routes=inner_routes)]
    return Starlette(
        routes=routes,
        lifespan=_combined_lifespan(mounts),
    )


app = create_app()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run App Builder Tools MCP servers on a single port"
    )
    parser.add_argument("--host", default=None, help="Bind host (default: HOST)")
    parser.add_argument(
        "-p", "--port", type=int, default=None, help="Bind port (default: PORT)"
    )
    parser.add_argument(
        "--servers",
        default="all",
        help="Comma-separated: element,component,component-catalog,component-code,event,app,api,knowledge,figma,upload or 'all'",
    )
    parser.add_argument("--reload", action="store_true", help="Reload on code changes")
    return parser.parse_args()


def _selected_specs(args: argparse.Namespace) -> list[McpMountSpec]:
    all_specs = _mount_specs()
    by_key = {spec.key: spec for spec in all_specs}

    raw = (args.servers or "all").strip().lower()
    keys = list(by_key) if raw in {"all", "*"} else [p.strip() for p in raw.split(",") if p.strip()]

    unknown = [k for k in keys if k not in by_key]
    if unknown:
        raise SystemExit(
            f"Unknown server(s): {', '.join(unknown)}. Valid: {', '.join(by_key)}, all"
        )

    return [by_key[k] for k in keys]


def _print_endpoints(specs: list[McpMountSpec], host: str, port: int) -> None:
    print(f"Starting MCP server on http://{host}:{port}", flush=True)
    for spec in specs:
        url = settings.mcp_endpoint_url(spec.mount_path, host=host, port=port)
        print(f"  - {spec.key}: {url} ({spec.label})", flush=True)


if __name__ == "__main__":
    args = _parse_args()
    specs = _selected_specs(args)
    host = args.host or settings.HOST
    port = args.port if args.port is not None else settings.PORT

    _print_endpoints(specs, host, port)
    uvicorn.run(
        create_app(specs),
        host=host,
        port=port,
        reload=args.reload,
        loop="asyncio",
    )
