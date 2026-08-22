# src/backend/Microservices/AiEngine/agent/public_data/executor.py

"""سازنده مجری (Executor) برای داده‌های عمومی (App Store)."""
from __future__ import annotations
from typing import Any

from agent.factory import AgentBuildSpec, build_agent
from core.llm_config import ResolvedLlmConfig
import settings

async def create_public_data_executor(
    checkpointer: Any,
    store: Any,
    *,
    llm: ResolvedLlmConfig | None = None,
    behavior_mode: str = "agent",
) -> Any:
    resolved = llm or ResolvedLlmConfig.from_request()

    executor_spec = AgentBuildSpec(
        name="public_data_executor",
        agent_kind="public_data_element",
        model=resolved.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=resolved.base_url,
        api_key=resolved.api_key,
    )
    
    return await build_agent(
        executor_spec,
        checkpointer=checkpointer,
        store=store,
        behavior_mode=behavior_mode,
    )