"""Product-level endpoints — create/edit a KCS product, then apps inside it."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from api import deps
from api.runner import resolve_thread_id, run_query, stream_response, stream_start_error
from api.prompts import frame_user_prompt
from api.schemas import ProductQueryRequest, QueryResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/product", tags=["product"])


@router.post("/query", response_model=QueryResponse)
async def product_query(body: ProductQueryRequest):
    """چت در سطح product — ساخت/ویرایش product و سپس app."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    thread_id = resolve_thread_id(body.thread_id)
    llm = body.resolve()
    agent = await deps.get_product_designer(llm, behavior_mode=body.behavior_mode)
    context = (
        f"projectGuid (context): `{body.project_id}`" if body.project_id else None
    )
    prompt = body.apply_uploaded_files(
        frame_user_prompt(
            body.prompt,
            behavior_mode=body.behavior_mode,
            context_line=context,
        )
    )
    return await run_query(agent, prompt, thread_id)


@router.post("/streamquery")
async def product_stream_query(body: ProductQueryRequest):
    """استریم SSE برای جریان سطح product."""
    if not body.has_input():
        raise HTTPException(status_code=400, detail="prompt is required")

    try:
        thread_id = resolve_thread_id(body.thread_id)
        llm = body.resolve()
        agent = await deps.get_product_designer(llm, behavior_mode=body.behavior_mode)
        context = (
            f"projectGuid (context): `{body.project_id}`" if body.project_id else None
        )
        prompt = body.apply_uploaded_files(
            frame_user_prompt(
                body.prompt,
                behavior_mode=body.behavior_mode,
                context_line=context,
            )
        )
        return stream_response(
            agent,
            prompt,
            thread_id,
            behavior_mode=body.behavior_mode,
        )
    except Exception as e:
        logger.error("Error starting product stream: %s", e, exc_info=True)
        raise stream_start_error(e) from e
