"""Entity endpoints — EntityDesigner domain entity level."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from api import deps
from api.prompts import entity_prompt
from api.runner import resolve_thread_id, run_query, stream_response, stream_start_error
from api.schemas import EntityQueryRequest, QueryResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/entity", tags=["entity"])


@router.post("/query", response_model=QueryResponse)
async def entity_query(body: EntityQueryRequest):
    """چت در سطح موجودیت — ساخت/ویرایش entity."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    thread_id = resolve_thread_id(body.thread_id)
    llm = body.resolve()
    agent = await deps.get_entity_designer(llm, behavior_mode=body.behavior_mode)
    return await run_query(
        agent,
        body.apply_uploaded_files(entity_prompt(body)),
        thread_id,
    )


@router.post("/streamquery")
async def entity_stream_query(body: EntityQueryRequest):
    """استریم SSE برای جریان سطح entity."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    try:
        thread_id = resolve_thread_id(body.thread_id)
        llm = body.resolve()
        agent = await deps.get_entity_designer(llm, behavior_mode=body.behavior_mode)
        return stream_response(
            agent,
            body.apply_uploaded_files(entity_prompt(body)),
            thread_id,
        )
    except Exception as e:
        logger.error("Error starting entity stream: %s", e, exc_info=True)
        raise stream_start_error(e) from e
