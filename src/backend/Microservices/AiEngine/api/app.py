"""FastAPI application factory for AiEngine."""
from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path

import settings
from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi

# ensure project root is on PYTHONPATH
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from api import deps
from api.middleware import register_forward_headers_middleware
from api.routers import app as app_router
from api.routers import (
    api_group,
    api_service,
    bounded_context,
    case_type,
    app_store,
    component_code,
    component_create,
    component_design,
    design_system,
    entity,
    log,
    meta,
    microservice,
    application_service_create,
    application_service_design,
    product,
    project,
    workflow,
)
from core.agent_logging import setup_agent_logging

DOCS_URL = f"{settings.API_PREFIX}/docs"
REDOC_URL = f"{settings.API_PREFIX}/redoc"
LOCAL_OPENAPI_URL = f"{settings.API_PREFIX}/openapi.json"
SAI_OPENAPI_URL = "/sai/openapi.json"

# FastAPI docs یک openapi_url ثابت می‌خواهد؛ local vs remote در startup انتخاب می‌شود.
OPENAPI_URL = (
    LOCAL_OPENAPI_URL
    if not settings.FRONT_INTERNAL_GATEWAY_URL
    else SAI_OPENAPI_URL
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with deps.db_lifespan():
        yield


def _build_api_router() -> APIRouter:
    api_router = APIRouter(prefix=settings.API_PREFIX)
    api_router.include_router(meta.router)
    api_router.include_router(log.router)
    api_router.include_router(component_design.router)
    api_router.include_router(component_code.router)
    api_router.include_router(component_create.router)
    api_router.include_router(project.router)
    api_router.include_router(product.router)
    api_router.include_router(app_router.router)
    api_router.include_router(app_store.router)
    api_router.include_router(design_system.router)
    api_router.include_router(microservice.router)
    api_router.include_router(bounded_context.router)
    api_router.include_router(entity.router)
    api_router.include_router(api_group.router)
    api_router.include_router(application_service_create.router)
    api_router.include_router(application_service_design.router)
    api_router.include_router(workflow.router)
    api_router.include_router(case_type.router)
    api_router.include_router(api_service.router)
    return api_router


def _install_custom_openapi(app: FastAPI) -> None:
    """OpenAPI schema بدون prefix؛ prefix فقط در زمان اجرا روی routeها اعمال می‌شود."""
    prefix = settings.API_PREFIX

    def custom_openapi() -> dict:
        if app.openapi_schema:
            return app.openapi_schema

        schema = get_openapi(
            title=app.title,
            version=app.version,
            routes=app.routes,
        )

        if prefix:
            schema["paths"] = {
                (path[len(prefix):] or "/") if path.startswith(prefix) else path: item
                for path, item in schema["paths"].items()
            }

        app.openapi_schema = schema
        return schema

    app.openapi = custom_openapi


def create_app() -> FastAPI:
    setup_agent_logging()

    app = FastAPI(
        lifespan=lifespan,
        docs_url=DOCS_URL,
        redoc_url=REDOC_URL,
        openapi_url=OPENAPI_URL,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r".*",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["*"],
    )
    register_forward_headers_middleware(app)

    app.include_router(_build_api_router())
    # _install_custom_openapi(app)
    return app

app = create_app()

if __name__ == "__main__":
    from core.server_runner import run_uvicorn

    run_uvicorn(app, host=settings.HOST, port=settings.PORT, reload=False)
