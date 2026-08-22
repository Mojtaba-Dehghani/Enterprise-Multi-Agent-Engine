from typing import Any

from langchain_core.callbacks.base import AsyncCallbackHandler
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.messages.base import BaseMessage, message_to_dict
import asyncio
import json
import logging

import settings
from agent.tool_error_middleware import tool_end_success
from core.agent_logging import AgentRunLogger, progress
from services.scope_hooks import handle_tool_end, handle_tool_start
from utils.execution_scope import execution_scope_run
from utils.request_headers import get_request_headers
from utils.tool_call_id import extract_stream_tool_call_id

logger = logging.getLogger(__name__)


def _message_content_to_str(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, dict):
                text = block.get("text")
                if text:
                    parts.append(str(text))
            elif isinstance(block, str):
                parts.append(block)
        return "".join(parts)
    return str(content)


def _collect_aimessage_texts(obj: Any, texts: list[str]) -> None:
    if isinstance(obj, AIMessage):
        text = _message_content_to_str(getattr(obj, "content", None)).strip()
        if text:
            texts.append(text)
        return
    if isinstance(obj, dict):
        for value in obj.values():
            _collect_aimessage_texts(value, texts)
    elif isinstance(obj, (list, tuple)):
        for value in obj:
            _collect_aimessage_texts(value, texts)


def _extract_chat_delta(event: dict) -> str | None:
    """متن توکن از رویداد on_chat_model_stream برای SSE ساده."""
    if event.get("event") != "on_chat_model_stream":
        return None
    chunk = (event.get("data") or {}).get("chunk")
    if chunk is None:
        return None
    text = _message_content_to_str(getattr(chunk, "content", None))
    return text if text else None


def _latest_ai_text_from_event(event: dict) -> str | None:
    """متن کامل AIMessage از chain_stream/end وقتی مدل توکن‌به‌توکن استریم نمی‌کند."""
    event_type = event.get("event")
    if event_type == "on_chat_model_stream":
        return None

    data = event.get("data") or {}
    texts: list[str] = []

    if event_type == "on_chain_stream":
        chunk = data.get("chunk")
        if chunk is not None:
            _collect_aimessage_texts(chunk, texts)
    elif event_type in ("on_chain_end", "on_chat_model_end"):
        for key in ("output", "chunk"):
            part = data.get(key)
            if part is not None:
                _collect_aimessage_texts(part, texts)

    return texts[-1] if texts else None


class _AssistantTextStream:
    """نگهداری متن assistant و تولید delta/out برای SSE."""

    def __init__(self) -> None:
        self._full = ""

    def push_token(self, delta: str) -> dict | None:
        if not delta:
            return None
        self._full += delta
        return {"type": "delta", "delta": delta}

    def push_full_text(self, new_text: str) -> dict | None:
        new_text = (new_text or "").strip()
        if not new_text or new_text == self._full:
            return None
        if new_text.startswith(self._full):
            delta = new_text[len(self._full) :]
            self._full = new_text
            return {"type": "delta", "delta": delta} if delta else None
        self._full = new_text
        return {"type": "out", "out": new_text}


def _sse_payload(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _first_int(*values: Any) -> int | None:
    for value in values:
        if isinstance(value, int) and value >= 0:
            return value
    return None


def _extract_usage_record(message: Any, event: dict) -> dict | None:
    """Extract model + token usage from AIMessage / AIMessageChunk when available."""
    if message is None:
        return None

    usage_meta = getattr(message, "usage_metadata", None) or {}
    if not isinstance(usage_meta, dict):
        usage_meta = {}

    resp_meta = getattr(message, "response_metadata", None) or {}
    if not isinstance(resp_meta, dict):
        resp_meta = {}

    token_usage = resp_meta.get("token_usage") or resp_meta.get("usage") or {}
    if not isinstance(token_usage, dict):
        token_usage = {}

    input_tokens = _first_int(
        usage_meta.get("input_tokens"),
        token_usage.get("prompt_tokens"),
        token_usage.get("input_tokens"),
    )
    output_tokens = _first_int(
        usage_meta.get("output_tokens"),
        token_usage.get("completion_tokens"),
        token_usage.get("output_tokens"),
    )
    total_tokens = _first_int(
        usage_meta.get("total_tokens"),
        token_usage.get("total_tokens"),
    )
    if total_tokens is None and input_tokens is not None and output_tokens is not None:
        total_tokens = input_tokens + output_tokens

    metadata = event.get("metadata") or {}
    model = (
        resp_meta.get("model_name")
        or metadata.get("ls_model_name")
        or settings.LLM_MODEL
    )

    return {
        "model": model,
        "agent": getattr(message, "name", None),
        "node": metadata.get("langgraph_node"),
        "finish_reason": resp_meta.get("finish_reason"),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
    }


class _ModelUsageTracker:
    """Aggregate LLM usage across UIAgent + subagents from astream_events."""

    def __init__(self) -> None:
        self._calls_by_run_id: dict[str, dict] = {}
        self.calls: list[dict] = []
        self.models: set[str] = set()
        self.input_tokens = 0
        self.output_tokens = 0
        self.total_tokens = 0

    def _recompute_totals(self) -> None:
        self.input_tokens = 0
        self.output_tokens = 0
        self.total_tokens = 0
        self.models = set()
        for call in self.calls:
            model = call.get("model")
            if model:
                self.models.add(str(model))
            for key, total_key in (
                ("input_tokens", "input_tokens"),
                ("output_tokens", "output_tokens"),
                ("total_tokens", "total_tokens"),
            ):
                value = call.get(key)
                if isinstance(value, int):
                    setattr(self, total_key, getattr(self, total_key) + value)

    def ingest_event(self, event: dict) -> None:
        event_type = event.get("event")
        if event_type not in ("on_chat_model_end", "on_chat_model_stream"):
            return

        if event_type == "on_chat_model_stream":
            message = (event.get("data") or {}).get("chunk")
            if not getattr(message, "usage_metadata", None):
                return
        else:
            message = (event.get("data") or {}).get("output")

        record = _extract_usage_record(message, event)
        if not record:
            return

        run_id = event.get("run_id")
        if run_id:
            existing = self._calls_by_run_id.get(run_id)
            if existing:
                for key in ("input_tokens", "output_tokens", "total_tokens"):
                    if record.get(key) is not None:
                        existing[key] = record[key]
                for key in ("model", "agent", "node", "finish_reason"):
                    if record.get(key) is not None:
                        existing[key] = record[key]
                self._recompute_totals()
                return
            self._calls_by_run_id[run_id] = record

        self.calls.append(record)
        self._recompute_totals()

    def to_payload(self, *, tool_calls: int) -> dict:
        payload: dict[str, Any] = {
            "type": "usage",
            "models": sorted(self.models),
            "default_model": settings.LLM_MODEL,
            "temperature": settings.LLM_TEMPERATURE,
            "model_calls": len(self.calls),
            "tool_calls": tool_calls,
            "calls": self.calls,
        }
        if self.input_tokens:
            payload["input_tokens"] = self.input_tokens
        if self.output_tokens:
            payload["output_tokens"] = self.output_tokens
        if self.total_tokens:
            payload["total_tokens"] = self.total_tokens
        return payload


class StrictCompletionTracker(AsyncCallbackHandler):
    def __init__(self, run_logger: AgentRunLogger | None = None):
        self.tool_calls_count = 0
        self.last_tools: list[str] = []
        self._run_logger = run_logger

    async def on_tool_start(
        self,
        serialized: dict,
        input_str: str,
        *,
        inputs: dict | None = None,
        **kwargs,
    ):
        self.tool_calls_count += 1
        tool_name = serialized.get("name", "unknown")
        self.last_tools.append(tool_name)
        tool_input = inputs if inputs is not None else input_str
        handle_tool_start(tool_name, tool_input)
        if self._run_logger:
            self._run_logger.tool_start(tool_name, self.tool_calls_count, tool_input)
        else:
            progress(f"  Tool #{self.tool_calls_count}: {tool_name}")

    async def on_tool_end(self, output: Any, **kwargs):
        tool_name = self.last_tools[-1] if self.last_tools else kwargs.get("name", "unknown")
        handle_tool_end(tool_name, output)
        if self._run_logger:
            self._run_logger.tool_end(tool_name, self.tool_calls_count, output)

    async def on_tool_error(self, error: BaseException, **kwargs):
        tool_name = self.last_tools[-1] if self.last_tools else kwargs.get("name", "unknown")
        tool_input = kwargs.get("inputs") or kwargs.get("input")
        if self._run_logger:
            self._run_logger.tool_error(
                tool_name,
                self.tool_calls_count,
                error,
                tool_input,
            )


async def send_prompt_to_agent(
    agent,
    user_message: str,
    thread_id: str,
    max_iterations: int = 100,
):
    run_logger = AgentRunLogger(thread_id, user_message)
    run_logger.start()

    tracker = StrictCompletionTracker(run_logger)

    config = {
        "recursion_limit": settings.AGENT_RECURSION_LIMIT,
        "configurable": {"thread_id": thread_id},
        "callbacks": [tracker],
    }

    messages = [HumanMessage(content=user_message)]
    input_state = {"messages": messages}

    with execution_scope_run(get_request_headers()):
        try:
            result: dict | None = None
            stream_modes = ["updates", "values"]

            async for mode, chunk in agent.astream(
                input_state,
                config=config,
                stream_mode=stream_modes,
            ):
                run_logger.log_stream(mode, chunk)
                if mode == "values" and isinstance(chunk, dict):
                    result = chunk

            if result is None:
                result = await agent.ainvoke(input_state, config=config)

            last_message = result["messages"][-1]
            output_text = str(getattr(last_message, "content", "") or "")

            run_logger.finish("success", tracker.tool_calls_count, output_text)

            return {
                "status": "success",
                "result": result,
                "steps": tracker.tool_calls_count,
                "output": last_message.content,
            }

        except Exception as e:
            run_logger.error(str(e))
            logger.error("Error during agent invocation: %s", e, exc_info=True)
            return {
                "status": "error",
                "error": str(e),
                "steps": tracker.tool_calls_count,
            }


async def send_prompt_to_agent_stream(
    agent,
    user_message: str,
    thread_id: str,
    max_iterations: int = 100,
    *,
    emit_debug_events: bool = False,
    behavior_mode: str = "agent",
):
    """استریم SSE — delta برای متن مدل، رویدادهای tool/chain اختیاری."""

    from core.behavior_mode import normalize_behavior_mode
    from services.plan_artifact import extract_plan_artifact, strip_plan_fence

    mode = normalize_behavior_mode(behavior_mode)

    run_logger = AgentRunLogger(thread_id, user_message, behavior_mode=mode)
    run_logger.start()
    tracker = StrictCompletionTracker(run_logger)

    config = {
        "recursion_limit": settings.AGENT_RECURSION_LIMIT,
        "configurable": {"thread_id": thread_id},
        "callbacks": [tracker],
    }
    messages = [HumanMessage(content=user_message)]

    def serialize_event_data(obj):
        if obj is None:
            return None
        if isinstance(obj, BaseMessage):
            return message_to_dict(obj)
        if hasattr(obj, "model_dump"):
            try:
                return obj.model_dump()
            except Exception:
                return str(obj)
        if isinstance(obj, dict):
            return {k: serialize_event_data(v) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)):
            return [serialize_event_data(v) for v in obj]
        if isinstance(obj, (str, int, float, bool)):
            return obj
        return str(obj)

    with execution_scope_run(get_request_headers()):
        yield _sse_payload({"type": "start", "thread_id": thread_id, "behavior_mode": mode})
        text_stream = _AssistantTextStream()
        usage_tracker = _ModelUsageTracker()

        try:
            async for event in agent.astream_events(
                {"messages": messages},
                config=config,
                version="v2",
            ):
                run_logger.log_stream("event", event)
                event_type = event.get("event")
                usage_tracker.ingest_event(event)

                token_delta = _extract_chat_delta(event)
                if token_delta:
                    payload = text_stream.push_token(token_delta)
                    if payload:
                        payload["thread_id"] = thread_id
                        yield _sse_payload(payload)

                ai_text = _latest_ai_text_from_event(event)
                if ai_text:
                    payload = text_stream.push_full_text(ai_text)
                    if payload:
                        payload["thread_id"] = thread_id
                        yield _sse_payload(payload)

                if event_type in ("on_tool_start", "on_tool_end", "on_tool_error"):
                    tool_name = event.get("name") or "unknown"
                    tool_call_id = extract_stream_tool_call_id(event)
                    if event_type == "on_tool_start":
                        start_payload: dict[str, Any] = {
                            "type": "tool",
                            "phase": "start",
                            "tool": tool_name,
                            "thread_id": thread_id,
                        }
                        if tool_call_id:
                            start_payload["tool_call_id"] = tool_call_id
                        yield _sse_payload(start_payload)
                        yield _sse_payload(
                            {
                                "type": "status",
                                "message": f"در حال اجرای {tool_name}…",
                                "thread_id": thread_id,
                            }
                        )
                    else:
                        if event_type == "on_tool_error":
                            error = (event.get("data") or {}).get("error")
                            success = False
                            err_msg = str(error) if error else "Tool failed"
                        else:
                            output = (event.get("data") or {}).get("output")
                            success, err_msg = tool_end_success(output)
                        end_payload: dict[str, Any] = {
                            "type": "tool",
                            "phase": "end",
                            "tool": tool_name,
                            "success": success,
                            "message": err_msg if not success else None,
                            "thread_id": thread_id,
                        }
                        if tool_call_id:
                            end_payload["tool_call_id"] = tool_call_id
                        yield _sse_payload(end_payload)

                if emit_debug_events:
                    payload = {
                        "type": "event",
                        "event": event_type,
                        "category": (
                            "model"
                            if event_type == "on_chat_model_stream"
                            else "tool"
                            if event_type in ("on_tool_start", "on_tool_end", "on_tool_error")
                            else "chain"
                        ),
                        "run": {
                            "id": event.get("run_id"),
                            "parent_ids": event.get("parent_ids", []),
                            "node": event.get("name"),
                        },
                        "meta": event.get("metadata", {}) or {},
                        "data": serialize_event_data(event.get("data", {}) or {}),
                        "thread_id": thread_id,
                    }
                    yield _sse_payload(payload)

                await asyncio.sleep(0)

            if mode == "plan":
                plan = extract_plan_artifact(text_stream._full)
                if plan:
                    # Replace streamed prose so ```plan+json``` is not shown twice
                    # (text bubble + plan card).
                    cleaned = strip_plan_fence(text_stream._full)
                    yield _sse_payload(
                        {"type": "out", "out": cleaned, "thread_id": thread_id}
                    )
                    plan_payload = {
                        "type": "plan",
                        "thread_id": thread_id,
                        **plan,
                    }
                    yield _sse_payload(plan_payload)
                    yield _sse_payload(
                        {
                            "type": "mode_suggestion",
                            "suggested": "agent",
                            "thread_id": thread_id,
                            "message": "پلن آماده است. برای اجرا به Agent بروید یا Build بزنید.",
                        }
                    )

            run_logger.finish(
                "success",
                tracker.tool_calls_count,
                text_stream._full,
            )
            usage_payload = usage_tracker.to_payload(tool_calls=tracker.tool_calls_count)
            usage_payload["thread_id"] = thread_id
            yield _sse_payload(usage_payload)
            yield _sse_payload({"type": "done", "thread_id": thread_id})

        except Exception as e:
            run_logger.error(str(e))
            logger.error("Streaming error: %s", e, exc_info=True)
            yield _sse_payload(
                {"type": "error", "message": str(e), "thread_id": thread_id}
            )
