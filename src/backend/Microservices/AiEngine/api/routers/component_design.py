"""Component design endpoints — element, state, property, event of an existing component."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from api import deps
from api.prompts import component_prompt
from api.runner import resolve_thread_id, run_query, stream_response, stream_start_error
from api.schemas import ComponentQueryRequest, QueryResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/component/design", tags=["component-design"])


@router.post("/query", response_model=QueryResponse)
async def component_design_query(body: ComponentQueryRequest):
    """چت در سطح یک کامپوننت موجود — element، state، property، event."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    thread_id = resolve_thread_id(body.thread_id)
    llm = body.resolve()
    agent = await deps.get_component_design_designer(llm, behavior_mode=body.behavior_mode)
    return await run_query(agent, body.apply_uploaded_files(component_prompt(body)), thread_id)


@router.post("/streamquery")
async def component_design_stream_query(body: ComponentQueryRequest):
    """استریم SSE برای طراحی داخل کامپوننت موجود."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    try:
        thread_id = resolve_thread_id(body.thread_id)
        llm = body.resolve()
        agent = await deps.get_component_design_designer(llm, behavior_mode=body.behavior_mode)
        return stream_response(
            agent,
            body.apply_uploaded_files(component_prompt(body)),
            thread_id,
            behavior_mode=body.behavior_mode,
        )
    except Exception as e:
        logger.error("Error starting component design stream: %s", e, exc_info=True)
        raise stream_start_error(e) from e
