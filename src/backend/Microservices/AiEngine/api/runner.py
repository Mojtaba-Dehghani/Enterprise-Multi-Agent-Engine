"""Shared helpers for running agents behind the API (query + SSE streaming)."""
from __future__ import annotations

import logging
import os

from fastapi import HTTPException
from fastapi.responses import StreamingResponse

from api.schemas import QueryResponse
from services.agent_runner import send_prompt_to_agent, send_prompt_to_agent_stream

logger = logging.getLogger(__name__)

_MCP_UNAVAILABLE_MARKER = "Cannot connect to AppBuilderTools MCP servers"


def resolve_thread_id(thread_id: str | None) -> str:
    return thread_id or os.urandom(32).hex()


def stream_start_error(exc: Exception) -> HTTPException:
    """Map a stream startup failure to an HTTP 500, preserving MCP hints."""
    detail = str(exc)
    if _MCP_UNAVAILABLE_MARKER not in detail:
        detail = f"Failed to start stream: {exc}"
    return HTTPException(status_code=500, detail=detail)


async def run_query(
    agent,
    prompt: str,
    thread_id: str,
) -> QueryResponse:
    try:
        out = await send_prompt_to_agent(agent, prompt, thread_id)
        if out.get("status") != "success":
            return QueryResponse(
                thread_id=thread_id,
                out="با خطا مواجه شد.",
                result=None,
            )
        return QueryResponse(
            thread_id=thread_id,
            out=out.get("output", ""),
            result=out.get("result"),
        )
    except Exception:
        return QueryResponse(
            thread_id=thread_id,
            out="خطای داخلی سرور",
            result=None,
        )


def stream_response(
    agent,
    prompt: str,
    thread_id: str,
    *,
    behavior_mode: str = "agent",
) -> StreamingResponse:
    async def event_generator():
        async for chunk in send_prompt_to_agent_stream(
            agent,
            prompt,
            thread_id,
            behavior_mode=behavior_mode,
        ):
            yield chunk

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "X-Thread-Id": thread_id,
        },
    )
