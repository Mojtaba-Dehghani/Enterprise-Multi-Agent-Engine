"""App-level endpoints — create/edit an app, then keep building inside it."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from api import deps
from api.runner import resolve_thread_id, run_query, stream_response, stream_start_error
from api.prompts import raw_prompt
from api.schemas import AppQueryRequest, QueryResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/app", tags=["app"])


@router.post("/query", response_model=QueryResponse)
async def app_query(body: AppQueryRequest):
    """چت در سطح اپ — ساخت/ویرایش اپ و سپس ادامهٔ ساخت داخل اپ."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    thread_id = resolve_thread_id(body.thread_id)
    llm = body.resolve()
    agent = await deps.get_app_designer(llm, behavior_mode=body.behavior_mode)
    return await run_query(agent, body.apply_uploaded_files(raw_prompt(body)), thread_id)


@router.post("/streamquery")
async def app_stream_query(body: AppQueryRequest):
    """استریم SSE برای جریان سطح اپ (ساخت/ویرایش اپ + ساخت داخل اپ)."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    try:
        thread_id = resolve_thread_id(body.thread_id)
        llm = body.resolve()
        agent = await deps.get_app_designer(llm, behavior_mode=body.behavior_mode)
        return stream_response(
            agent,
            body.apply_uploaded_files(raw_prompt(body)),
            thread_id,
            behavior_mode=body.behavior_mode,
        )
    except Exception as e:
        logger.error("Error starting app stream: %s", e, exc_info=True)
        raise stream_start_error(e) from e
