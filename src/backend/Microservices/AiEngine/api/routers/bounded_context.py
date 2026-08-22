"""Bounded context endpoints — EntityDesigner bounded context level."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from api import deps
from api.prompts import bounded_context_prompt
from api.runner import resolve_thread_id, run_query, stream_response, stream_start_error
from api.schemas import BoundedContextQueryRequest, QueryResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/bounded-context", tags=["bounded-context"])


@router.post("/query", response_model=QueryResponse)
async def bounded_context_query(body: BoundedContextQueryRequest):
    """چت در سطح حوزه کسب‌وکار — ساخت/ویرایش bounded context و زیرمجموعه‌ها."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    thread_id = resolve_thread_id(body.thread_id)
    llm = body.resolve()
    agent = await deps.get_bounded_context_designer(llm, behavior_mode=body.behavior_mode)
    return await run_query(
        agent,
        body.apply_uploaded_files(bounded_context_prompt(body)),
        thread_id,
    )


@router.post("/streamquery")
async def bounded_context_stream_query(body: BoundedContextQueryRequest):
    """استریم SSE برای جریان سطح bounded context."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    try:
        thread_id = resolve_thread_id(body.thread_id)
        llm = body.resolve()
        agent = await deps.get_bounded_context_designer(llm, behavior_mode=body.behavior_mode)
        return stream_response(
            agent,
            body.apply_uploaded_files(bounded_context_prompt(body)),
            thread_id,
        )
    except Exception as e:
        logger.error("Error starting bounded-context stream: %s", e, exc_info=True)
        raise stream_start_error(e) from e
