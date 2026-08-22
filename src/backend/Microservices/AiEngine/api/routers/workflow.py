"""Workflow endpoints — WorkDesigner process (فرایند) level."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from api import deps
from api.prompts import workflow_prompt
from api.runner import resolve_thread_id, run_query, stream_response, stream_start_error
from api.schemas import QueryResponse, WorkflowQueryRequest

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/workflow", tags=["workflow"])


@router.post("/query", response_model=QueryResponse)
async def workflow_query(body: WorkflowQueryRequest):
    """چت در سطح فرایند — ساخت workflow و import BPMN."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    thread_id = resolve_thread_id(body.thread_id)
    llm = body.resolve()
    agent = await deps.get_workflow_designer(llm, behavior_mode=body.behavior_mode)
    return await run_query(
        agent,
        body.apply_uploaded_files(workflow_prompt(body)),
        thread_id,
    )


@router.post("/streamquery")
async def workflow_stream_query(body: WorkflowQueryRequest):
    """استریم SSE برای جریان سطح workflow."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    try:
        thread_id = resolve_thread_id(body.thread_id)
        llm = body.resolve()
        agent = await deps.get_workflow_designer(llm, behavior_mode=body.behavior_mode)
        return stream_response(
            agent,
            body.apply_uploaded_files(workflow_prompt(body)),
            thread_id,
        )
    except Exception as e:
        logger.error("Error starting workflow stream: %s", e, exc_info=True)
        raise stream_start_error(e) from e
