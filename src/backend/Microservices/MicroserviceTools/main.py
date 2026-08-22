"""MicroserviceTools — EntityDesigner MCP proxies on one port."""

from __future__ import annotations

import argparse
import contextlib
from dataclasses import dataclass

import settings
import uvicorn
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from servers.api_group import mcp as api_group_mcp
from servers.bounded_context import mcp as bounded_context_mcp
from servers.entity import mcp as entity_mcp
from servers.microservice import mcp as microservice_mcp
from servers.application_service import mcp as application_service_mcp

__all__ = ["app", "create_app"]


@dataclass(frozen=True)
class McpMountSpec:
    key: str
    label: str
    mount_path: str
    mcp: object


def _mount_specs() -> list[McpMountSpec]:
    return [
        McpMountSpec(
            key="microservice",
            label=settings.MICROSERVICE_MCP_DISPLAY_NAME,
            mount_path=settings.MICROSERVICE_MCP_MOUNT_PATH,
            mcp=microservice_mcp,
        ),
        McpMountSpec(
            key="bounded-context",
            label=settings.BOUNDED_CONTEXT_MCP_DISPLAY_NAME,
            mount_path=settings.BOUNDED_CONTEXT_MCP_MOUNT_PATH,
            mcp=bounded_context_mcp,
        ),
        McpMountSpec(
            key="entity",
            label=settings.ENTITY_MCP_DISPLAY_NAME,
            mount_path=settings.ENTITY_MCP_MOUNT_PATH,
            mcp=entity_mcp,
        ),
        McpMountSpec(
            key="api-group",
            label=settings.API_GROUP_MCP_DISPLAY_NAME,
            mount_path=settings.API_GROUP_MCP_MOUNT_PATH,
            mcp=api_group_mcp,
        ),
        McpMountSpec(
            key="application-service",
            label=settings.APPLICATION_SERVICE_MCP_DISPLAY_NAME,
            mount_path=settings.APPLICATION_SERVICE_MCP_MOUNT_PATH,
            mcp=application_service_mcp,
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
        description="Run MicroserviceTools MCP server"
    )
    parser.add_argument("--host", default=None, help="Bind host (default: HOST)")
    parser.add_argument(
        "-p", "--port", type=int, default=None, help="Bind port (default: PORT)"
    )
    parser.add_argument("--reload", action="store_true", help="Reload on code changes")
    return parser.parse_args()


def _print_endpoints(specs: list[McpMountSpec], host: str, port: int) -> None:
    print(f"Starting MicroserviceTools MCP server on http://{host}:{port}", flush=True)
    for spec in specs:
        url = settings.mcp_endpoint_url(spec.mount_path, host=host, port=port)
        print(f"  - {spec.key}: {url} ({spec.label})", flush=True)


if __name__ == "__main__":
    args = _parse_args()
    specs = _mount_specs()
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
