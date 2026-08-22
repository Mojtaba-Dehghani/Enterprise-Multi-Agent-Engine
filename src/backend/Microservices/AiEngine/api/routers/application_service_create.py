"""ApplicationService create endpoints — catalog lifecycle plus internal design delegation."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from api import deps
from api.prompts import application_service_prompt
from api.runner import resolve_thread_id, run_query, stream_response, stream_start_error
from api.schemas import ApplicationServiceQueryRequest, QueryResponse

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/application-service/create",
    tags=["application-service-create"],
)


@router.post("/query", response_model=QueryResponse)
async def application_service_create_query(body: ApplicationServiceQueryRequest):
    """Create an ApplicationService and optionally delegate its internal design."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    thread_id = resolve_thread_id(body.thread_id)
    llm = body.resolve()
    agent = await deps.get_application_service_create_designer(
        llm, behavior_mode=body.behavior_mode
    )
    return await run_query(
        agent,
        body.apply_uploaded_files(application_service_prompt(body)),
        thread_id,
    )


@router.post("/streamquery")
async def application_service_create_stream_query(body: ApplicationServiceQueryRequest):
    """Stream the ApplicationService creation graph over SSE."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    try:
        thread_id = resolve_thread_id(body.thread_id)
        llm = body.resolve()
        agent = await deps.get_application_service_create_designer(
            llm, behavior_mode=body.behavior_mode
        )
        return stream_response(
            agent,
            body.apply_uploaded_files(application_service_prompt(body)),
            thread_id,
            behavior_mode=body.behavior_mode,
        )
    except Exception as exc:
        logger.error(
            "Error starting ApplicationService create stream: %s",
            exc,
            exc_info=True,
        )
        raise stream_start_error(exc) from exc
