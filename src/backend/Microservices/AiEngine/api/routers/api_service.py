"""Backend API endpoints — CRUD + swagger import via the API agent."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from api import deps
from api.prompts import api_service_prompt
from api.runner import resolve_thread_id, run_query, stream_response, stream_start_error
from api.schemas import ApiServiceQueryRequest, QueryResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/service", tags=["service"])


def _require_input(body: ApiServiceQueryRequest) -> None:
    if not body.has_input() and body.swagger is None:
        raise HTTPException(
            status_code=400, detail="prompt, swagger or files is required"
        )


@router.post("/query", response_model=QueryResponse)
async def api_service_query(body: ApiServiceQueryRequest):
    """چت در سطح سرویس‌های بکند — ساخت/ویرایش/حذف سرویس یا درون‌ریزی swagger."""
    _require_input(body)

    thread_id = resolve_thread_id(body.thread_id)
    llm = body.resolve()
    agent = await deps.get_api_designer(llm, behavior_mode=body.behavior_mode)
    return await run_query(agent, body.apply_uploaded_files(api_service_prompt(body)), thread_id)


@router.post("/streamquery")
async def api_service_stream_query(body: ApiServiceQueryRequest):
    """استریم SSE برای جریان سرویس‌ها (CRUD + import swagger)."""
    _require_input(body)

    try:
        thread_id = resolve_thread_id(body.thread_id)
        llm = body.resolve()
        agent = await deps.get_api_designer(llm, behavior_mode=body.behavior_mode)
        return stream_response(
            agent,
            body.apply_uploaded_files(api_service_prompt(body)),
            thread_id,
            behavior_mode=body.behavior_mode,
        )
    except Exception as e:
        logger.error("Error starting api service stream: %s", e, exc_info=True)
        raise stream_start_error(e) from e
