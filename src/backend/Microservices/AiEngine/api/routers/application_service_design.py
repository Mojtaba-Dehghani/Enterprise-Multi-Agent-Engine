"""ApplicationService design endpoints — work inside one existing service."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from api import deps
from api.prompts import application_service_prompt
from api.runner import resolve_thread_id, run_query, stream_response, stream_start_error
from api.schemas import ApplicationServiceQueryRequest, QueryResponse

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/application-service/design",
    tags=["application-service-design"],
)


def _require_application_service_id(body: ApplicationServiceQueryRequest) -> None:
    if not body.application_service_id:
        raise HTTPException(status_code=400, detail="applicationServiceId is required")


@router.post("/query", response_model=QueryResponse)
async def application_service_design_query(body: ApplicationServiceQueryRequest):
    """Analyze or mutate the selected existing ApplicationService."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")
    _require_application_service_id(body)

    thread_id = resolve_thread_id(body.thread_id)
    llm = body.resolve()
    agent = await deps.get_application_service_design_designer(
        llm, behavior_mode=body.behavior_mode
    )
    return await run_query(
        agent,
        body.apply_uploaded_files(application_service_prompt(body)),
        thread_id,
    )


@router.post("/streamquery")
async def application_service_design_stream_query(body: ApplicationServiceQueryRequest):
    """Stream the selected ApplicationService design graph over SSE."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")
    _require_application_service_id(body)

    try:
        thread_id = resolve_thread_id(body.thread_id)
        llm = body.resolve()
        agent = await deps.get_application_service_design_designer(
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
            "Error starting ApplicationService design stream: %s",
            exc,
            exc_info=True,
        )
        raise stream_start_error(exc) from exc
