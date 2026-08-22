"""API group endpoints — EntityDesigner api_group level."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from api import deps
from api.prompts import api_group_prompt
from api.runner import resolve_thread_id, run_query, stream_response, stream_start_error
from api.schemas import ApiGroupQueryRequest, QueryResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api-group", tags=["api-group"])


@router.post("/query", response_model=QueryResponse)
async def api_group_query(body: ApiGroupQueryRequest):
    """چت در سطح API Group و ApplicationServiceهای عمومی آن."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    thread_id = resolve_thread_id(body.thread_id)
    llm = body.resolve()
    agent = await deps.get_api_group_designer(llm, behavior_mode=body.behavior_mode)
    return await run_query(
        agent,
        body.apply_uploaded_files(api_group_prompt(body)),
        thread_id,
    )


@router.post("/streamquery")
async def api_group_stream_query(body: ApiGroupQueryRequest):
    """استریم SSE برای جریان سطح api group."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    try:
        thread_id = resolve_thread_id(body.thread_id)
        llm = body.resolve()
        agent = await deps.get_api_group_designer(llm, behavior_mode=body.behavior_mode)
        return stream_response(
            agent,
            body.apply_uploaded_files(api_group_prompt(body)),
            thread_id,
        )
    except Exception as e:
        logger.error("Error starting api-group stream: %s", e, exc_info=True)
        raise stream_start_error(e) from e
