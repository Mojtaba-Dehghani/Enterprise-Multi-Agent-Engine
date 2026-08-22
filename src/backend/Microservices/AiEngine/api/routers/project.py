"""Project-level endpoints — create/edit a workspace project, then products and apps."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from api import deps
from api.runner import resolve_thread_id, run_query, stream_response, stream_start_error
from api.prompts import raw_prompt
from api.schemas import ProjectQueryRequest, QueryResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/project", tags=["project"])


@router.post("/query", response_model=QueryResponse)
async def project_query(body: ProjectQueryRequest):
    """چت در سطح پروژه — ساخت/ویرایش project و سپس product/app."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    thread_id = resolve_thread_id(body.thread_id)
    llm = body.resolve()
    agent = await deps.get_project_designer(llm, behavior_mode=body.behavior_mode)
    return await run_query(agent, body.apply_uploaded_files(raw_prompt(body)), thread_id)


@router.post("/streamquery")
async def project_stream_query(body: ProjectQueryRequest):
    """استریم SSE برای جریان سطح project."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    try:
        thread_id = resolve_thread_id(body.thread_id)
        llm = body.resolve()
        agent = await deps.get_project_designer(llm, behavior_mode=body.behavior_mode)
        return stream_response(
            agent,
            body.apply_uploaded_files(raw_prompt(body)),
            thread_id,
            behavior_mode=body.behavior_mode,
        )
    except Exception as e:
        logger.error("Error starting project stream: %s", e, exc_info=True)
        raise stream_start_error(e) from e
