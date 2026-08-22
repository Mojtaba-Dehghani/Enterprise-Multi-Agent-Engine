"""Detailed per-run file logs + compact JSONL index. Console: one line per step."""
from __future__ import annotations

import json
import logging
import re
import sys
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any, TextIO

from langchain_core.messages import AIMessage, BaseMessage, ToolMessage

import settings
from agent.tool_error_middleware import is_tool_failure

_console = logging.getLogger("agent.progress")
_index = logging.getLogger("agent.index")

_NODE_LABELS: dict[str, str] = {
    "model": "Model inference",
    "tools": "Tool execution",
    "SummarizationMiddleware.before_model": "Summarizing history",
    "TodoListMiddleware.after_model": "Updating todo list",
    "MemoryMiddleware.before_agent": "Loading memory",
    "SkillsMiddleware.before_agent": "Loading skills",
    "PatchToolCallsMiddleware.before_agent": "Patching tool calls",
}


def setup_agent_logging() -> None:
    """Console logger + rotating JSONL index at logs/agent.log."""
    log_dir = settings.LOG_DIR
    log_dir.mkdir(parents=True, exist_ok=True)
    settings.LOG_RUNS_DIR.mkdir(parents=True, exist_ok=True)

    for logger in (_console, _index):
        logger.handlers.clear()
        logger.propagate = False

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(logging.Formatter("%(message)s"))
    _console.addHandler(console_handler)
    _console.setLevel(logging.INFO)

    index_path = log_dir / settings.AGENT_LOG_FILE
    index_handler = RotatingFileHandler(
        index_path,
        maxBytes=settings.AGENT_LOG_ROTATE_BYTES,
        backupCount=settings.AGENT_LOG_ROTATE_BACKUPS,
        encoding="utf-8",
    )
    index_handler.setLevel(logging.INFO)
    index_handler.setFormatter(logging.Formatter("%(message)s"))
    _index.addHandler(index_handler)
    _index.setLevel(logging.INFO)


def progress(message: str) -> None:
    """Emit a single-line summary to the console."""
    _console.info(message)


def _unwrap_channel_value(val: Any) -> Any:
    """Unwrap LangGraph Overwrite and other reducer wrappers."""
    if val is None:
        return None
    if type(val).__name__ == "Overwrite" and hasattr(val, "value"):
        return val.value
    if isinstance(val, dict) and "__overwrite__" in val:
        return val["__overwrite__"]
    return val


def _serialize(data: Any) -> str:
    try:
        return json.dumps(data, ensure_ascii=False, indent=2, default=str)
    except (TypeError, ValueError):
        return repr(data)


def _truncate(text: str, max_len: int) -> str:
    text = text.strip()
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def _preview_value(value: Any, max_len: int) -> str:
    if value is None:
        return "null"
    if isinstance(value, str):
        return _truncate(value, max_len)
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, (list, tuple)):
        if not value:
            return "[]"
        if len(value) <= 3 and all(isinstance(v, (str, int, float, bool, type(None))) for v in value):
            return _truncate(_serialize(list(value)), max_len)
        return f"<{len(value)} items>"
    if isinstance(value, dict):
        if not value:
            return "{}"
        return _truncate(_serialize(value), max_len)
    return _truncate(str(value), max_len)


def _try_parse_json(text: str) -> Any | None:
    stripped = text.strip()
    if not stripped.startswith(("{", "[")):
        return None
    try:
        return json.loads(stripped)
    except (json.JSONDecodeError, TypeError):
        return None


def _normalize_for_trace(value: Any) -> Any:
    """Normalize tool/model payloads into plain JSON-friendly structures."""
    if value is None:
        return None
    if isinstance(value, ToolMessage):
        return _normalize_for_trace(value.content)
    if isinstance(value, BaseMessage):
        return _normalize_for_trace(getattr(value, "content", None))
    if hasattr(value, "content") and not isinstance(value, (dict, list, str, bytes)):
        content = getattr(value, "content", None)
        if content is not None and content is not value:
            return _normalize_for_trace(content)
    if isinstance(value, BaseException):
        return str(value)
    if isinstance(value, str):
        parsed = _try_parse_json(value)
        return parsed if parsed is not None else value
    if isinstance(value, dict):
        if "runtime" in value and len(value) == 1:
            return _normalize_for_trace(value["runtime"])
        cleaned = {k: v for k, v in value.items() if k != "runtime"}
        if len(cleaned) == 1 and "content" in cleaned:
            return _normalize_for_trace(cleaned["content"])
        return {k: _normalize_for_trace(v) for k, v in cleaned.items()}
    if isinstance(value, (list, tuple)):
        if not value:
            return []
        if all(isinstance(item, dict) and item.get("type") == "text" for item in value):
            parsed_blocks: list[Any] = []
            for block in value:
                text = block.get("text", "")
                parsed = _try_parse_json(str(text))
                parsed_blocks.append(parsed if parsed is not None else text)
            if len(parsed_blocks) == 1:
                return parsed_blocks[0]
            return parsed_blocks
        return [_normalize_for_trace(item) for item in value]
    return value


def _summarize_large_list(items: list[Any]) -> Any:
    max_items = settings.AGENT_LOG_TRACE_LIST_ITEMS
    count = len(items)
    if count <= max_items:
        return items

    if all(isinstance(item, dict) for item in items):
        keys = set().union(*(item.keys() for item in items[:5]))
        if keys <= {"elementType", "name", "type", "guid", "controlType"}:
            if "elementType" in keys or "controlType" in keys:
                labels = [
                    str(
                        item.get("elementType")
                        or item.get("controlType")
                        or item.get("name")
                        or item.get("guid")
                        or item
                    )
                    for item in items
                ]
                shown = ", ".join(labels[:max_items])
                omitted = count - max_items
                if omitted > 0:
                    return f"[{count} items] {shown}, ... (+{omitted} more)"
                return f"[{count} items] {shown}"

        if "guid" in keys or "success" in keys:
            return {
                "count": count,
                "preview": items[:max_items],
                "omitted": count - max_items,
            }

    return {
        "count": count,
        "preview": items[:max_items],
        "omitted": count - max_items,
    }


def _compact_for_trace(value: Any) -> Any:
    normalized = _normalize_for_trace(value)
    if isinstance(normalized, list):
        return _summarize_large_list(normalized)
    if isinstance(normalized, dict):
        data = normalized.get("data")
        if isinstance(data, list) and len(data) > settings.AGENT_LOG_TRACE_LIST_ITEMS:
            compact = dict(normalized)
            compact["data"] = _summarize_large_list(data)
            return compact
    return normalized


def _format_trace_value(value: Any, max_chars: int | None = None) -> str:
    """Pretty JSON for trace logs; only truncate very large payloads."""
    limit = max_chars or settings.AGENT_LOG_TRACE_MAX_CHARS
    compact = _compact_for_trace(value)

    if isinstance(compact, str) and not compact.startswith(("{", "[")):
        if len(compact) <= limit:
            return compact
        return _truncate(compact, limit)

    text = _serialize(compact)
    if len(text) <= limit:
        return text

    lines = text.splitlines()
    kept: list[str] = []
    used = 0
    budget = limit - 48
    for line in lines:
        next_len = used + len(line) + 1
        if next_len > budget:
            break
        kept.append(line)
        used = next_len

    omitted = len(text) - used
    kept.append(f"... ({omitted} chars omitted, {len(text)} total)")
    return "\n".join(kept)


def _format_tool_call_trace(tc: Any) -> str:
    if isinstance(tc, dict):
        name = tc.get("name") or "?"
        args = tc.get("args") or {}
    else:
        name = getattr(tc, "name", "?")
        args = getattr(tc, "args", {}) or {}
    return f"• {name}\n{_format_trace_value(args)}"


def _extract_tool_input(raw: Any) -> Any:
    """Strip LangChain runtime noise from tool inputs."""
    if not isinstance(raw, dict):
        return raw
    cleaned = {k: v for k, v in raw.items() if k != "runtime"}
    return cleaned or raw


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


def _format_tool_call(tc: Any) -> str:
    if isinstance(tc, dict):
        name = tc.get("name") or "?"
        args = tc.get("args") or {}
    else:
        name = getattr(tc, "name", "?")
        args = getattr(tc, "args", {}) or {}
    return f"{name}({_preview_value(args, settings.AGENT_LOG_TOOL_PREVIEW)})"


def _summarize_message(msg: Any) -> Any:
    if isinstance(msg, BaseMessage):
        entry: dict[str, Any] = {"type": type(msg).__name__}
        if getattr(msg, "name", None):
            entry["name"] = msg.name
        if isinstance(msg, AIMessage):
            tool_calls = getattr(msg, "tool_calls", None) or []
            if tool_calls:
                entry["tool_calls"] = [
                    tc.get("name") if isinstance(tc, dict) else getattr(tc, "name", str(tc))
                    for tc in tool_calls
                ]
            content = getattr(msg, "content", None)
            if content:
                text = str(content)
                entry["content_preview"] = text[:300] + "..." if len(text) > 300 else text
        elif isinstance(msg, ToolMessage):
            content = getattr(msg, "content", None)
            if content:
                text = str(content)
                entry["content_preview"] = text[:500] + "..." if len(text) > 500 else text
        else:
            content = getattr(msg, "content", None)
            if content:
                text = str(content)
                entry["content_preview"] = text[:200] + "..." if len(text) > 200 else text
        return entry
    return str(msg)[:200]


def _summarize_messages_list(messages: Any) -> list[Any]:
    if not isinstance(messages, (list, tuple)):
        return [{"note": type(messages).__name__, "preview": str(messages)[:300]}]
    return [_summarize_message(msg) for msg in messages]


def _summarize_state(state: Any) -> dict[str, Any]:
    """Summarize graph state for VALUES blocks."""
    if not isinstance(state, dict):
        return {"raw": str(state)[:500]}

    messages = _unwrap_channel_value(state.get("messages"))
    if not isinstance(messages, (list, tuple)):
        messages = []
    todos = _unwrap_channel_value(state.get("todos"))
    if not isinstance(todos, (list, tuple)):
        todos = []

    summary: dict[str, Any] = {
        "message_count": len(messages),
        "todos_count": len(todos),
    }
    if messages:
        last = messages[-1]
        if isinstance(last, BaseMessage):
            summary["last_message"] = {
                "type": type(last).__name__,
                "name": getattr(last, "name", None),
            }
            if isinstance(last, AIMessage):
                tool_calls = getattr(last, "tool_calls", None) or []
                if tool_calls:
                    summary["last_message"]["tool_calls"] = [
                        tc.get("name") if isinstance(tc, dict) else getattr(tc, "name", str(tc))
                        for tc in tool_calls
                    ]
                content = getattr(last, "content", None)
                if content:
                    text = str(content)
                    summary["last_message"]["content_preview"] = (
                        text[:300] + "..." if len(text) > 300 else text
                    )
            elif isinstance(last, ToolMessage):
                content = getattr(last, "content", None)
                if content:
                    text = str(content)
                    summary["last_message"]["content_preview"] = (
                        text[:500] + "..." if len(text) > 500 else text
                    )
    return summary


def _summarize_update(node: str, payload: Any) -> Any:
    """Summarize a single node update for the log file."""
    if payload is None:
        return None
    if not isinstance(payload, dict):
        return {"node": node, "payload": str(payload)[:500]}

    result: dict[str, Any] = {"node": node}
    for key, raw_val in payload.items():
        val = _unwrap_channel_value(raw_val)
        if key == "messages":
            result["new_messages"] = _summarize_messages_list(val)
        elif isinstance(val, (list, tuple)):
            result[key] = f"<{len(val)} items>"
        elif isinstance(val, dict):
            result[key] = {k: str(v)[:100] for k, v in list(val.items())[:10]}
        else:
            result[key] = str(val)[:300] if val is not None else None
    return result


def _node_label(node: str) -> str:
    return _NODE_LABELS.get(node, node)


def _cleanup_old_run_logs(runs_dir: Path) -> None:
    max_files = settings.AGENT_LOG_MAX_RUN_FILES
    if max_files <= 0:
        return
    patterns = ("*.log", f"*{settings.AGENT_LOG_TRACE_SUFFIX}")
    seen: set[Path] = set()
    files: list[Path] = []
    for pattern in patterns:
        for path in runs_dir.glob(pattern):
            if path not in seen:
                seen.add(path)
                files.append(path)
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    for old in files[max_files:]:
        try:
            old.unlink()
        except OSError:
            pass


class AgentRunLogger:
    """Detailed log per request in logs/runs/; agent.log stays a small index."""

    def __init__(
        self,
        thread_id: str,
        prompt: str,
        *,
        behavior_mode: str = "agent",
    ) -> None:
        self.thread_id = thread_id
        self.prompt = prompt
        self.behavior_mode = behavior_mode
        self._started_at = datetime.now(timezone.utc)
        self._last_message_count: int | None = None
        self._tool_count = 0
        self._run_path: Path | None = None
        self._run_file: TextIO | None = None
        self._trace_path: Path | None = None
        self._trace_file: TextIO | None = None
        self._last_model_signature: str | None = None

    def _open_run_log(self) -> None:
        if not settings.AGENT_LOG_TO_FILE or not settings.AGENT_LOG_PER_RUN:
            return
        safe_thread = re.sub(r"[^\w\-]", "_", self.thread_id)
        # یک فایل per thread؛ runهای بعدی همان thread به انتهای فایل append می‌شوند.
        settings.LOG_RUNS_DIR.mkdir(parents=True, exist_ok=True)
        self._run_path = settings.LOG_RUNS_DIR / f"{safe_thread}.log"
        self._run_file = open(self._run_path, "a", encoding="utf-8")

        if settings.AGENT_LOG_TRACE:
            self._trace_path = (
                settings.LOG_RUNS_DIR / f"{safe_thread}{settings.AGENT_LOG_TRACE_SUFFIX}"
            )
            self._trace_file = open(self._trace_path, "a", encoding="utf-8")
            self._trace_header()

    def _close_run_log(self) -> None:
        if self._run_file is not None:
            self._run_file.close()
            self._run_file = None
        if self._trace_file is not None:
            self._trace_file.close()
            self._trace_file = None

    def _write_block(self, section: str, data: Any) -> None:
        if self._run_file is None:
            return
        sep = "─" * 72
        ts = datetime.now().isoformat(timespec="seconds")
        body = _serialize(data)
        self._run_file.write(
            f"\n{sep}\n{ts} | {section} | thread={self.thread_id}\n{sep}\n{body}\n"
        )
        self._run_file.flush()

    def _trace_header(self) -> None:
        if self._trace_file is None:
            return
        sep = "═" * 72
        ts = self._started_at.strftime("%Y-%m-%d %H:%M:%S UTC")
        prompt_preview = _truncate(self.prompt, settings.AGENT_LOG_PROMPT_PREVIEW)
        self._trace_file.write(
            f"{sep}\n"
            f"RUN {self.thread_id} | {ts}\n"
            f"BEHAVIOR_MODE: {self.behavior_mode}\n"
            f"{sep}\n"
            f"PROMPT:\n  {prompt_preview.replace(chr(10), chr(10) + '  ')}\n\n"
        )
        self._trace_file.flush()

    def _trace_line(self, label: str, detail: str = "") -> None:
        if self._trace_file is None:
            return
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {label}"
        if detail:
            line = f"{line}\n  {detail.replace(chr(10), chr(10) + '  ')}"
        self._trace_file.write(f"{line}\n")
        self._trace_file.flush()

    def _trace_model_output(self, message: AIMessage) -> None:
        tool_calls = getattr(message, "tool_calls", None) or []
        if tool_calls:
            signature = "|".join(_format_trace_value(tc) for tc in tool_calls)
            if signature == self._last_model_signature:
                return
            self._last_model_signature = signature
            lines = "\n".join(_format_tool_call_trace(tc) for tc in tool_calls)
            self._trace_line(f"MODEL → tool_calls ({len(tool_calls)})", lines)
            return

        text = _message_content_to_str(getattr(message, "content", None)).strip()
        if not text:
            return
        signature = f"text:{text[:200]}"
        if signature == self._last_model_signature:
            return
        self._last_model_signature = signature
        self._trace_line(
            "MODEL → response",
            _format_trace_value(text),
        )

    def _trace_from_update(self, node: str, payload: Any) -> None:
        if node != "model" or not isinstance(payload, dict):
            return
        messages = _unwrap_channel_value(payload.get("messages"))
        if not isinstance(messages, (list, tuple)):
            return
        for msg in messages:
            if isinstance(msg, AIMessage):
                self._trace_model_output(msg)

    def _trace_from_event(self, event: dict) -> None:
        if not isinstance(event, dict):
            return

        event_type = event.get("event")
        if event_type == "on_chat_model_end":
            output = (event.get("data") or {}).get("output")
            if isinstance(output, AIMessage):
                self._trace_model_output(output)

    def start(self) -> None:
        progress(
            f">> Run started (thread={self.thread_id[:8]}..., mode={self.behavior_mode})"
        )
        self._open_run_log()
        self._write_block(
            "START",
            {
                "thread_id": self.thread_id,
                "behavior_mode": self.behavior_mode,
                "prompt": self.prompt,
            },
        )

    def log_stream(self, mode: str, chunk: Any) -> None:
        ts = datetime.now().strftime("%H:%M:%S")

        try:
            if mode == "updates" and isinstance(chunk, dict):
                for node, payload in chunk.items():
                    label = _node_label(node)
                    progress(f"  [{ts}] {label}")
                    self._write_block(f"UPDATE | {node}", _summarize_update(node, payload))
                    self._trace_from_update(node, payload)
                return

            if mode == "values":
                summary = _summarize_state(chunk)
                self._last_message_count = summary.get("message_count")
                progress(f"  [{ts}] State updated ({self._last_message_count or '?'} messages)")
                self._write_block("VALUES (summary)", summary)
                return

            if mode == "event":
                self._trace_from_event(chunk if isinstance(chunk, dict) else {})
                self._write_block("EVENT", str(chunk)[:8000])
                return

            progress(f"  [{ts}] {mode}")
            self._write_block(mode.upper(), str(chunk)[:2000])
        except Exception as exc:
            progress(f"  [{ts}] (log error: {exc})")
            self._write_block("LOG_ERROR", {"mode": mode, "error": str(exc)})

    def tool_start(self, tool_name: str, index: int, tool_input: Any = None) -> None:
        self._tool_count = index
        progress(f"  [{self._ts()}] Tool #{index}: {tool_name}")
        self._write_block(
            "TOOL_START",
            {
                "tool": tool_name,
                "index": index,
                "input": tool_input,
            },
        )
        if tool_input is not None and self._trace_file is not None:
            cleaned = _extract_tool_input(tool_input)
            self._trace_line(
                f"TOOL #{index} {tool_name} → start",
                f"IN:\n{_format_trace_value(cleaned)}",
            )

    def tool_end(self, tool_name: str, index: int, output: Any = None) -> None:
        status = getattr(output, "status", None) if output is not None else None
        content = getattr(output, "content", output)
        trace_out = _normalize_for_trace(content)
        outcome = "failed" if is_tool_failure(trace_out, status=status) else "ok"
        self._write_block(
            "TOOL_END",
            {
                "tool": tool_name,
                "index": index,
                "output": output,
                "outcome": outcome,
            },
        )
        self._trace_line(
            f"TOOL #{index} {tool_name} → {outcome}",
            f"OUT:\n{_format_trace_value(trace_out)}",
        )

    def tool_error(self, tool_name: str, index: int, error: Any, tool_input: Any = None) -> None:
        self._write_block(
            "TOOL_ERROR",
            {
                "tool": tool_name,
                "index": index,
                "error": str(error),
                "input": tool_input,
            },
        )
        parts: list[str] = []
        if tool_input is not None:
            cleaned = _extract_tool_input(tool_input)
            parts.append(f"IN:\n{_format_trace_value(cleaned)}")
        parts.append(f"ERR:\n{_format_trace_value(error)}")
        self._trace_line(f"TOOL #{index} {tool_name} → error", "\n".join(parts))

    def _ts(self) -> str:
        return datetime.now().strftime("%H:%M:%S")

    def finish(self, status: str, steps: int, output_preview: str = "") -> None:
        preview = (output_preview[:120] + "...") if len(output_preview) > 120 else output_preview
        progress(f"OK Done — status: {status} | tools: {steps}")
        if preview:
            progress(f"  Response: {preview}")
        self._write_block(
            "END",
            {"status": status, "tool_steps": steps, "output_preview": preview},
        )
        duration_ms = int((datetime.now(timezone.utc) - self._started_at).total_seconds() * 1000)
        if self._trace_file is not None:
            sep = "─" * 72
            response_line = (
                f"\n  response: {_preview_value(preview, settings.AGENT_LOG_RESPONSE_PREVIEW)}"
                if preview
                else ""
            )
            self._trace_file.write(
                f"\n{sep}\n"
                f"END | status={status} | tools={steps} | duration={duration_ms}ms"
                f"{response_line}\n"
            )
            self._trace_file.flush()
        self._finalize(status=status, tools=steps, error=None)

    def error(self, message: str) -> None:
        progress(f"ERR Error: {message}")
        self._write_block("ERROR", {"message": message})
        duration_ms = int((datetime.now(timezone.utc) - self._started_at).total_seconds() * 1000)
        if self._trace_file is not None:
            sep = "─" * 72
            self._trace_file.write(
                f"\n{sep}\n"
                f"END | status=error | tools={self._tool_count} | duration={duration_ms}ms\n"
                f"  error: {_preview_value(message, settings.AGENT_LOG_RESPONSE_PREVIEW)}\n"
            )
            self._trace_file.flush()
        self._finalize(status="error", tools=self._tool_count, error=message)

    def _finalize(self, *, status: str, tools: int, error: str | None) -> None:
        self._close_run_log()

        if not settings.AGENT_LOG_TO_FILE:
            return

        if self._run_path is not None:
            _cleanup_old_run_logs(settings.LOG_RUNS_DIR)

        ended_at = datetime.now(timezone.utc)
        duration_ms = int((ended_at - self._started_at).total_seconds() * 1000)
        index_entry: dict[str, Any] = {
            "ts": ended_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "thread_id": self.thread_id,
            "status": status,
            "tools": tools,
            "duration_ms": duration_ms,
            "messages": self._last_message_count,
        }
        if self._run_path is not None:
            index_entry["run_log"] = str(
                self._run_path.relative_to(settings.LOG_DIR)
            ).replace("\\", "/")
        if self._trace_path is not None:
            index_entry["trace_log"] = str(
                self._trace_path.relative_to(settings.LOG_DIR)
            ).replace("\\", "/")
        if error:
            index_entry["error"] = error[:200]
        _index.info(json.dumps(index_entry, ensure_ascii=False))
