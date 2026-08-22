"""Component create endpoints — pages, layouts, catalog and design within them."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from api import deps
from api.prompts import component_create_prompt
from api.runner import resolve_thread_id, run_query, stream_response, stream_start_error
from api.schemas import ComponentCreateQueryRequest, QueryResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/component/create", tags=["component-create"])


@router.post("/query", response_model=QueryResponse)
async def component_create_query(body: ComponentCreateQueryRequest):
    """چت در سطح ساخت کامپوننت — ایجاد کامپوننت/صفحه/لیاوت و طراحی داخل آن."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    thread_id = resolve_thread_id(body.thread_id)
    llm = body.resolve()
    agent = await deps.get_component_create_designer(llm, behavior_mode=body.behavior_mode)
    return await run_query(agent, body.apply_uploaded_files(component_create_prompt(body)), thread_id)


@router.post("/streamquery")
async def component_create_stream_query(body: ComponentCreateQueryRequest):
    """استریم SSE برای جریان ساخت کامپوننت (کاتالوگ + طراحی کامپوننت)."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    try:
        thread_id = resolve_thread_id(body.thread_id)
        llm = body.resolve()
        agent = await deps.get_component_create_designer(llm, behavior_mode=body.behavior_mode)
        return stream_response(
            agent,
            body.apply_uploaded_files(component_create_prompt(body)),
            thread_id,
            behavior_mode=body.behavior_mode,
        )
    except Exception as e:
        logger.error("Error starting component create stream: %s", e, exc_info=True)
        raise stream_start_error(e) from e
