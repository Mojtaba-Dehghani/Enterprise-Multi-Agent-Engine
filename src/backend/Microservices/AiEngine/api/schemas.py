"""Pydantic request/response models for the AiEngine API."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from core.behavior_mode import DEFAULT_BEHAVIOR_MODE
from core.llm_config import ResolvedLlmConfig


class QueryResponse(BaseModel):
    thread_id: str
    out: str
    result: object | None = None


class UploadedFile(BaseModel):
    """A user-uploaded file. Only the upload-session id travels in the request;
    the agent's tools fetch the bytes internally by that id (never the content)."""
    session_id: str
    name: str = ""
    mime: str = ""


class LlmRequestOptions(BaseModel):
    llm_base_url: str | None = None
    llm_api_key: str | None = None
    llm_model: str | None = None
    # Optional Figma personal access token for this request. Overrides the
    # server-side FIGMA_API_TOKEN; forwarded to figma-server via x-figma-token.
    figma_token: str | None = None
    # User-uploaded files of any kind (a Swagger spec, an image for a component,
    # …). The frontend uploads them to the Upload service and sends only the
    # resulting session ids here; tools fetch the content internally by id.
    files: list[UploadedFile] | None = None
    # Agent = mutate; Plan = research + plan artifact; Ask = answer only.
    behavior_mode: Literal["agent", "plan", "ask"] = DEFAULT_BEHAVIOR_MODE

    def resolve(self) -> ResolvedLlmConfig:
        return ResolvedLlmConfig.from_request(
            llm_base_url=self.llm_base_url,
            llm_api_key=self.llm_api_key,
            llm_model=self.llm_model,
        )

    def _valid_files(self) -> list["UploadedFile"]:
        return [f for f in (self.files or []) if (f.session_id or "").strip()]

    def has_input(self) -> bool:
        prompt = getattr(self, "prompt", "") or ""
        return bool(prompt.strip()) or bool(self._valid_files())

    def apply_uploaded_files(self, prompt: str) -> str:
        """Append a note listing uploaded files (by session id), if any.

        Keeps file content out of the prompt: load
        ``/skills/upload/read-uploaded-file/SKILL.md`` and call ``read_uploaded_file``.
        """
        files = self._valid_files()
        if not files:
            return prompt

        lines: list[str] = []
        for f in files:
            sid = f.session_id.strip()
            label = (f.name or "").strip() or "file"
            mime = (f.mime or "").strip()
            suffix = f" ({mime})" if mime else ""
            lines.append(f"- «{label}»{suffix} → session=`{sid}`")

        note = (
            "کاربر این فایل‌ها را آپلود کرده است (محتوای آن‌ها را مستقیم نداری؛ "
            "طبق /skills/upload/read-uploaded-file/SKILL.md با session id بخوان):\n"
            + "\n".join(lines)
        )
        return f"{prompt}\n\n{note}".strip() if prompt.strip() else note


class ComponentQueryRequest(LlmRequestOptions):
    prompt: str
    component_id: str = Field(..., min_length=1)
    thread_id: str | None = None


class ComponentCreateQueryRequest(LlmRequestOptions):
    prompt: str
    app_id: str | None = None
    thread_id: str | None = None


class AppQueryRequest(LlmRequestOptions):
    prompt: str
    thread_id: str | None = None


class DesignSystemQueryRequest(LlmRequestOptions):
    prompt: str
    thread_id: str | None = None


class ProjectQueryRequest(LlmRequestOptions):
    prompt: str
    thread_id: str | None = None


class ProductQueryRequest(LlmRequestOptions):
    prompt: str
    project_id: str | None = None
    thread_id: str | None = None


class ApiServiceQueryRequest(LlmRequestOptions):
    # Either `prompt` (natural-language request) or `swagger` (import) is required.
    prompt: str = ""
    app_id: str | None = None
    # OpenAPI 3 spec for bulk import — a JSON object or a JSON string.
    swagger: dict | str | None = None
    thread_id: str | None = None


class MicroserviceQueryRequest(LlmRequestOptions):
    prompt: str
    project_id: str | None = None
    thread_id: str | None = None


class BoundedContextQueryRequest(LlmRequestOptions):
    prompt: str
    microservice_id: str | None = None
    thread_id: str | None = None


class EntityQueryRequest(LlmRequestOptions):
    prompt: str
    bounded_context_id: str | None = None
    thread_id: str | None = None


class ApiGroupQueryRequest(LlmRequestOptions):
    prompt: str
    bounded_context_id: str | None = None
    thread_id: str | None = None


class ApplicationServiceQueryRequest(LlmRequestOptions):
    prompt: str
    application_service_id: str | None = None
    api_group_id: str | None = None
    entity_id: str | None = None
    microservice_id: str | None = None
    thread_id: str | None = None


class WorkflowQueryRequest(LlmRequestOptions):
    prompt: str
    bounded_context_id: str | None = None
    microservice_id: str | None = None
    thread_id: str | None = None


class CaseTypeQueryRequest(LlmRequestOptions):
    prompt: str
    bounded_context_id: str | None = None
    main_entity_id: str | None = None
    thread_id: str | None = None
