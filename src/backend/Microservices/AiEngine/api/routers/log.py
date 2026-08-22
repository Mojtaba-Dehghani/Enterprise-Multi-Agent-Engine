"""Serve per-thread agent run logs and upstream tool-call logs."""
from __future__ import annotations

import re

import httpx
import settings
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse
from utils.tool_call_log_routes import safe_tool_call_id, tools_base_url

router = APIRouter(tags=["log"])


def _safe_thread_id(thread_id: str) -> str:
    """Match AgentRunLogger filename sanitization."""
    return re.sub(r"[^\w\-]", "_", thread_id)


def _trace_log_path(thread_id: str):
    safe = _safe_thread_id(thread_id)
    if not safe:
        raise HTTPException(status_code=400, detail="thread_id is required")
    runs_dir = settings.LOG_RUNS_DIR.resolve()
    path = (runs_dir / f"{safe}{settings.AGENT_LOG_TRACE_SUFFIX}").resolve()
    try:
        path.relative_to(runs_dir)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="invalid thread_id") from exc
    return path


@router.get("/log/tool-call/{service}/{tool_call_id}")
async def get_tool_call_log(service: str, tool_call_id: str):
    """Proxy upstream tool-call log from the matching Tools microservice."""
    safe_id = safe_tool_call_id(tool_call_id)
    if not safe_id:
        raise HTTPException(status_code=400, detail="tool_call_id is required")

    base = tools_base_url(service)
    if not base:
        from utils.tool_call_log_routes import TOOL_CALL_SERVICES

        allowed = ", ".join(sorted(TOOL_CALL_SERVICES))
        raise HTTPException(
            status_code=400,
            detail=f"unknown service={service!r}; allowed: {allowed}",
        )

    url = f"{base}/upstream-logs/{safe_id}"

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url)
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"failed to reach tools service: {exc}",
        ) from exc

    if response.status_code == 404:
        raise HTTPException(
            status_code=404,
            detail=f"tool call log not found for id={tool_call_id!r}",
        )
    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=(
                f"tools service returned {response.status_code}: "
                f"{response.text[:500]}"
            ),
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise HTTPException(
            status_code=502,
            detail="tools service returned non-JSON body",
        ) from exc
    return JSONResponse(payload)


@router.get("/log/{thread_id}", response_class=PlainTextResponse)
async def get_thread_trace_log(thread_id: str):
    """
    Return the agent trace log for a chat thread.

    File: `logs/runs/{thread_id}.trace.log` (same naming as AgentRunLogger).
    """
    path = _trace_log_path(thread_id)
    if not path.is_file():
        raise HTTPException(
            status_code=404,
            detail=f"trace log not found for thread_id={thread_id!r}",
        )
    try:
        content = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"failed to read trace log: {exc}",
        ) from exc
    return PlainTextResponse(content=content, media_type="text/plain; charset=utf-8")
