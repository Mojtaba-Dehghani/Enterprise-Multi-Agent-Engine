"""Bounded context executor — bounded context mutations."""
from __future__ import annotations

from agent.factory import AgentBuildSpec, build_agent
from core.llm_config import ResolvedLlmConfig
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="BoundedContextExecutor",
        agent_kind="bounded_context_element",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_bounded_context_executor(
    checkpointer,
    store,
    *,
    llm: ResolvedLlmConfig | None = None,
):
    resolved = llm or ResolvedLlmConfig.from_request()
    return await build_agent(_spec(resolved), checkpointer, store)
