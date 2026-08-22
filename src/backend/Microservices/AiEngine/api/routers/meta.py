"""Health checks and the graph catalog."""
from __future__ import annotations

import settings
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter(tags=["meta"])

prefix = settings.API_PREFIX


@router.get("/openapi.json", include_in_schema=False)
async def openapi_json(request: Request) -> JSONResponse:
    return JSONResponse(request.app.openapi())


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.get("/health_metrics")
async def health_metrics():
    return {"status": "ok"}


@router.get("/")
async def root_health():
    return {"status": "ok"}


@router.get("/graphs")
async def graphs():
    return {
        "graphs": [
            {
                "name": "component-design",
                "type": "runnable",
                "endpoints": [
                    f"{prefix}/component/design/query",
                    f"{prefix}/component/design/streamquery",
                ],
                "nodes": ["ComponentDesigner", "ComponentExecutor"],
            },
            {
                "name": "component-code-assistant",
                "type": "runnable",
                "endpoints": [
                    f"{prefix}/component/code/query",
                    f"{prefix}/component/code/streamquery",
                ],
                "nodes": ["ComponentCodeAssistant"],
            },
            {
                "name": "component-create",
                "type": "runnable",
                "endpoints": [
                    f"{prefix}/component/create/query",
                    f"{prefix}/component/create/streamquery",
                ],
                "nodes": [
                    "ComponentCreateDesigner",
                    "ComponentCreateExecutor",
                    "ComponentDesigner",
                    "ComponentExecutor",
                ],
            },
            {
                "name": "project-designer",
                "type": "runnable",
                "endpoints": [
                    f"{prefix}/project/query",
                    f"{prefix}/project/streamquery",
                ],
                "nodes": [
                    "ProjectDesigner",
                    "ProjectExecutor",
                    "ProductDesigner",
                    "ProductExecutor",
                    "AppDesigner",
                    "AppExecutor",
                    "MicroserviceDesigner",
                    "ComponentCreateDesigner",
                    "ApiDesigner",
                ],
            },
            {
                "name": "product-designer",
                "type": "runnable",
                "endpoints": [
                    f"{prefix}/product/query",
                    f"{prefix}/product/streamquery",
                ],
                "nodes": [
                    "ProductDesigner",
                    "ProductExecutor",
                    "AppDesigner",
                    "AppExecutor",
                    "MicroserviceDesigner",
                    "ComponentCreateDesigner",
                    "ApiDesigner",
                ],
            },
            {
                "name": "app-designer",
                "type": "runnable",
                "endpoints": [
                    f"{prefix}/app/query",
                    f"{prefix}/app/streamquery",
                ],
                "nodes": [
                    "AppDesigner",
                    "AppExecutor",
                    "ComponentCreateDesigner",
                    "ComponentCreateExecutor",
                    "ComponentDesigner",
                    "ComponentExecutor",
                ],
            },
            {
                "name": "microservice-designer",
                "type": "runnable",
                "endpoints": [
                    f"{prefix}/microservice/query",
                    f"{prefix}/microservice/streamquery",
                ],
                "nodes": [
                    "MicroserviceDesigner",
                    "MicroserviceExecutor",
                    "BoundedContextDesigner",
                    "BoundedContextExecutor",
                    "EntityDesigner",
                    "EntityExecutor",
                    "ApiGroupDesigner",
                    "ApiGroupExecutor",
                    "ApplicationServiceCreateDesigner",
                    "ApplicationServiceCreateExecutor",
                    "ApplicationServiceDesigner",
                    "ApplicationServiceExecutor",
                    "WorkflowDesigner",
                    "WorkflowExecutor",
                    "CaseTypeDesigner",
                    "CaseTypeExecutor",
                ],
            },
            {
                "name": "bounded-context-designer",
                "type": "runnable",
                "endpoints": [
                    f"{prefix}/bounded-context/query",
                    f"{prefix}/bounded-context/streamquery",
                ],
                "nodes": [
                    "BoundedContextDesigner",
                    "BoundedContextExecutor",
                    "EntityDesigner",
                    "EntityExecutor",
                    "ApiGroupDesigner",
                    "ApiGroupExecutor",
                    "ApplicationServiceCreateDesigner",
                    "ApplicationServiceCreateExecutor",
                    "ApplicationServiceDesigner",
                    "ApplicationServiceExecutor",
                    "WorkflowDesigner",
                    "WorkflowExecutor",
                    "CaseTypeDesigner",
                    "CaseTypeExecutor",
                ],
            },
            {
                "name": "entity-designer",
                "type": "runnable",
                "endpoints": [
                    f"{prefix}/entity/query",
                    f"{prefix}/entity/streamquery",
                ],
                "nodes": [
                    "EntityDesigner",
                    "EntityExecutor",
                    "ApplicationServiceCreateDesigner",
                    "ApplicationServiceCreateExecutor",
                    "ApplicationServiceDesigner",
                    "ApplicationServiceExecutor",
                ],
            },
            {
                "name": "api-group-designer",
                "type": "runnable",
                "endpoints": [
                    f"{prefix}/api-group/query",
                    f"{prefix}/api-group/streamquery",
                ],
                "nodes": [
                    "ApiGroupDesigner",
                    "ApiGroupExecutor",
                    "ApplicationServiceCreateDesigner",
                    "ApplicationServiceCreateExecutor",
                    "ApplicationServiceDesigner",
                    "ApplicationServiceExecutor",
                ],
            },
            {
                "name": "application-service-create",
                "type": "runnable",
                "endpoints": [
                    f"{prefix}/application-service/create/query",
                    f"{prefix}/application-service/create/streamquery",
                ],
                "nodes": [
                    "ApplicationServiceCreateDesigner",
                    "ApplicationServiceCreateExecutor",
                    "ApplicationServiceDesigner",
                    "ApplicationServiceExecutor",
                ],
            },
            {
                "name": "application-service-design",
                "type": "runnable",
                "endpoints": [
                    f"{prefix}/application-service/design/query",
                    f"{prefix}/application-service/design/streamquery",
                ],
                "nodes": ["ApplicationServiceDesigner", "ApplicationServiceExecutor"],
            },
            {
                "name": "workflow-designer",
                "type": "runnable",
                "endpoints": [
                    f"{prefix}/workflow/query",
                    f"{prefix}/workflow/streamquery",
                ],
                "nodes": ["WorkflowDesigner", "WorkflowExecutor"],
            },
            {
                "name": "case-type-designer",
                "type": "runnable",
                "endpoints": [
                    f"{prefix}/case-type/query",
                    f"{prefix}/case-type/streamquery",
                ],
                "nodes": ["CaseTypeDesigner", "CaseTypeExecutor"],
            },
            {
                "name": "api-designer",
                "type": "runnable",
                "endpoints": [
                    f"{prefix}/service/query",
                    f"{prefix}/service/streamquery",
                ],
                "nodes": ["ApiDesigner", "ApiExecutor"],
            },
        ]
    }
