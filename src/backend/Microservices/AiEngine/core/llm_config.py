"""تنظیمات LLM قابل override از ورودی درخواست."""
from __future__ import annotations

from dataclasses import dataclass

import settings


@dataclass(frozen=True)
class ResolvedLlmConfig:
    base_url: str
    api_key: str
    model: str

    @classmethod
    def from_request(
        cls,
        *,
        llm_base_url: str | None = None,
        llm_api_key: str | None = None,
        llm_model: str | None = None,
    ) -> ResolvedLlmConfig:
        return cls(
            base_url=(llm_base_url or settings.LLM_BASE_URL).strip(),
            api_key=(llm_api_key or settings.LLM_API_KEY).strip(),
            model=(llm_model or settings.LLM_MODEL).strip(),
        )

    def is_default(self) -> bool:
        return (
            self.base_url == settings.LLM_BASE_URL
            and self.api_key == settings.LLM_API_KEY
            and self.model == settings.LLM_MODEL
        )

    def cache_key(self) -> str:
        return f"{self.base_url}\0{self.api_key}\0{self.model}"
