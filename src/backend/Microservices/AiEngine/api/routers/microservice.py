"""Microservice-level endpoints — EntityDesigner domain model."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from api import deps
from api.prompts import microservice_prompt
from api.runner import resolve_thread_id, run_query, stream_response, stream_start_error
from api.schemas import MicroserviceQueryRequest, QueryResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/microservice", tags=["microservice"])


@router.post("/query", response_model=QueryResponse)
async def microservice_query(body: MicroserviceQueryRequest):
    """چت در سطح میکروسرویس — ساخت/ویرایش میکروسرویس و مدل دامنه."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    thread_id = resolve_thread_id(body.thread_id)
    llm = body.resolve()
    agent = await deps.get_microservice_designer(llm, behavior_mode=body.behavior_mode)
    return await run_query(agent, body.apply_uploaded_files(microservice_prompt(body)), thread_id)


@router.post("/streamquery")
async def microservice_stream_query(body: MicroserviceQueryRequest):
    """استریم SSE برای جریان سطح میکروسرویس."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    try:
        thread_id = resolve_thread_id(body.thread_id)
        llm = body.resolve()
        agent = await deps.get_microservice_designer(llm, behavior_mode=body.behavior_mode)
        return stream_response(
            agent,
            body.apply_uploaded_files(microservice_prompt(body)),
            thread_id,
            behavior_mode=body.behavior_mode,
        )
    except Exception as e:
        logger.error("Error starting microservice stream: %s", e, exc_info=True)
        raise stream_start_error(e) from e
