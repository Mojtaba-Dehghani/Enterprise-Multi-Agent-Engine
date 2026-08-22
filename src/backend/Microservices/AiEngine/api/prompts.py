"""Build the user-facing prompt text sent to each agent graph."""
from __future__ import annotations

from api.schemas import (
    ApiGroupQueryRequest,
    ApiServiceQueryRequest,
    BoundedContextQueryRequest,
    CaseTypeQueryRequest,
    ComponentCreateQueryRequest,
    ComponentQueryRequest,
    EntityQueryRequest,
    MicroserviceQueryRequest,
    ApplicationServiceQueryRequest,
    WorkflowQueryRequest,
)
from core.behavior_mode import normalize_behavior_mode


def frame_user_prompt(
    user_prompt: str,
    *,
    behavior_mode: str | None,
    context_line: str | None = None,
) -> str:
    """Mode-aware framing so Plan/Ask are not phrased as execute orders."""
    mode = normalize_behavior_mode(behavior_mode)
    text = (user_prompt or "").strip()
    parts: list[str] = []
    if context_line and context_line.strip():
        parts.append(context_line.strip())

    if mode == "plan":
        parts.append(
            "حالت: Plan. هدف تولید یک طرح اجرایی (plan) قابل Build است. "
            "درخواست کاربر را به‌عنوان نیازمندی برای برنامه‌ریزی ببین، نه دستور اجرا. "
            "هیچ تغییری روی محصول اعمال نکن و از ابزارهای write/mutation استفاده نکن. "
            "اگر نیازمندی‌های مسدودکننده باز است (مثلاً سرویس/هدف مشخص نیست)، "
            "فقط سوال‌های حیاتی بپرس و `plan+json` نده. "
            "فقط وقتی طرح قابل اجرا شد، در پایان `plan+json` بده."
        )
        if text:
            parts.append(f"درخواست کاربر:\n{text}")
        return "\n\n".join(parts).strip()

    if mode == "ask":
        parts.append(
            "حالت: Ask. فقط پاسخ بده. هیچ تغییری اعمال نکن و طرح اجرایی نساز "
            "مگر کاربر صریحاً بخواهد (در آن صورت به Plan هدایت کن)."
        )
        if text:
            parts.append(f"سؤال/درخواست کاربر:\n{text}")
        return "\n\n".join(parts).strip()

    # Agent — keep legacy execute framing when a scope line is provided.
    if context_line and context_line.strip() and text:
        # context_line already includes execute wording for agent callers
        return f"{context_line.strip()}\n{text}".strip()
    if text:
        return text
    return (context_line or "").strip()


def component_prompt(body: ComponentQueryRequest) -> str:
    mode = normalize_behavior_mode(body.behavior_mode)
    if mode == "agent":
        return (
            f"در کامپوننت با شناسه {body.component_id} دستور زیر را اجرا کن:\n"
            f"{body.prompt}"
        )
    return frame_user_prompt(
        body.prompt,
        behavior_mode=mode,
        context_line=f"محدوده: کامپوننت `{body.component_id}`",
    )


def component_code_prompt(body: ComponentQueryRequest) -> str:
    base = (
        f"این یک کامپوننت custom-code است. component_id: {body.component_id}\n"
        f"برای کد: get_component_code / update_component_code. "
        f"برای property: ابزارهای component-server (مثلاً create_component_property)."
    )
    mode = normalize_behavior_mode(body.behavior_mode)
    if mode == "agent":
        return f"{base}\n{body.prompt}"
    return frame_user_prompt(
        body.prompt,
        behavior_mode=mode,
        context_line=base,
    )


def component_create_prompt(body: ComponentCreateQueryRequest) -> str:
    mode = normalize_behavior_mode(body.behavior_mode)
    if mode == "agent":
        if body.app_id:
            return (
                f"در اپ با شناسه {body.app_id} دستور زیر را اجرا کن:\n"
                f"{body.prompt}"
            )
        return body.prompt
    context = f"محدوده: اپ `{body.app_id}`" if body.app_id else None
    return frame_user_prompt(
        body.prompt,
        behavior_mode=mode,
        context_line=context,
    )


def api_service_prompt(body: ApiServiceQueryRequest) -> str:
    mode = normalize_behavior_mode(body.behavior_mode)
    swagger_note = None
    if body.swagger is not None:
        # import_swagger accepts sessionId only — do not embed the JSON for the agent
        # to re-pass (large specs corrupt). Prefer uploaded files + session id.
        swagger_note = (
            "یک مشخصات OpenAPI 3 برای درون‌ریزی آمده است، اما ابزار "
            "`import_swagger` فقط `sessionId` آپلود را می‌پذیرد. "
            "اگر session آپلود در پیام هست همان را بده؛ وگرنه از کاربر بخواه "
            "فایل را آپلود کند و session id بفرستد. محتوای swagger را در آرگومان tool نگذار."
        )

    if mode == "agent":
        parts: list[str] = []
        if body.app_id:
            parts.append(f"در اپ با شناسه {body.app_id} کار کن.")
        if body.prompt:
            parts.append(body.prompt)
        if swagger_note:
            parts.append(swagger_note)
        return "\n".join(parts).strip()

    framed = frame_user_prompt(
        body.prompt or "",
        behavior_mode=mode,
        context_line=f"محدوده: اپ `{body.app_id}`" if body.app_id else None,
    )
    if swagger_note:
        return f"{framed}\n\n{swagger_note}".strip()
    return framed


def _with_context_hint(prompt: str, *, label: str, value: str | None) -> str:
    if not value:
        return prompt
    hint = f"{label}: `{value}`"
    return f"{prompt}\n\n{hint}".strip() if prompt.strip() else hint


def _framed_with_hints(
    body,
    *,
    hints: list[tuple[str, str | None]],
) -> str:
    mode = normalize_behavior_mode(getattr(body, "behavior_mode", None))
    prompt = getattr(body, "prompt", "") or ""
    if mode == "agent":
        out = prompt
        for label, value in hints:
            out = _with_context_hint(out, label=label, value=value)
        return out
    context_bits = [f"{label}: `{value}`" for label, value in hints if value]
    context_line = "\n".join(context_bits) if context_bits else None
    return frame_user_prompt(prompt, behavior_mode=mode, context_line=context_line)


def microservice_prompt(body: MicroserviceQueryRequest) -> str:
    return _framed_with_hints(
        body,
        hints=[("projectGuid (context)", body.project_id)],
    )


def bounded_context_prompt(body: BoundedContextQueryRequest) -> str:
    return _framed_with_hints(
        body,
        hints=[("microserviceId (context)", body.microservice_id)],
    )


def entity_prompt(body: EntityQueryRequest) -> str:
    return _framed_with_hints(
        body,
        hints=[("boundedContextId (context)", body.bounded_context_id)],
    )


def api_group_prompt(body: ApiGroupQueryRequest) -> str:
    return _framed_with_hints(
        body,
        hints=[("boundedContextId (context)", body.bounded_context_id)],
    )


def application_service_prompt(body: ApplicationServiceQueryRequest) -> str:
    return _framed_with_hints(
        body,
        hints=[
            ("applicationServiceId (context)", body.application_service_id),
            ("apiGroupId (context)", body.api_group_id),
            ("entityId (context)", body.entity_id),
            ("microServiceId (context)", body.microservice_id),
        ],
    )


def workflow_prompt(body: WorkflowQueryRequest) -> str:
    return _framed_with_hints(
        body,
        hints=[
            ("boundedContextId (context)", body.bounded_context_id),
            ("microServiceId (context)", body.microservice_id),
        ],
    )


def case_type_prompt(body: CaseTypeQueryRequest) -> str:
    return _framed_with_hints(
        body,
        hints=[
            ("boundedContextId (context)", body.bounded_context_id),
            ("mainEntityId (context)", body.main_entity_id),
        ],
    )


def raw_prompt(body) -> str:
    """Frame a bare ``body.prompt`` (app / project / design_system / …)."""
    return frame_user_prompt(
        getattr(body, "prompt", "") or "",
        behavior_mode=getattr(body, "behavior_mode", None),
    )
