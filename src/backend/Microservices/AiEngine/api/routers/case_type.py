"""Case type endpoints — WorkDesigner case/file (پرونده) level."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from api import deps
from api.prompts import case_type_prompt
from api.runner import resolve_thread_id, run_query, stream_response, stream_start_error
from api.schemas import CaseTypeQueryRequest, QueryResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/case-type", tags=["case-type"])


@router.post("/query", response_model=QueryResponse)
async def case_type_query(body: CaseTypeQueryRequest):
    """چت در سطح پرونده — ساخت case type و import CMMN."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    thread_id = resolve_thread_id(body.thread_id)
    llm = body.resolve()
    agent = await deps.get_case_type_designer(llm, behavior_mode=body.behavior_mode)
    return await run_query(
        agent,
        body.apply_uploaded_files(case_type_prompt(body)),
        thread_id,
    )


@router.post("/streamquery")
async def case_type_stream_query(body: CaseTypeQueryRequest):
    """استریم SSE برای جریان سطح case type."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    try:
        thread_id = resolve_thread_id(body.thread_id)
        llm = body.resolve()
        agent = await deps.get_case_type_designer(llm, behavior_mode=body.behavior_mode)
        return stream_response(
            agent,
            body.apply_uploaded_files(case_type_prompt(body)),
            thread_id,
        )
    except Exception as e:
        logger.error("Error starting case-type stream: %s", e, exc_info=True)
        raise stream_start_error(e) from e
