"""ApplicationService designer — plans changes inside one existing service."""
from __future__ import annotations

from deepagents import CompiledSubAgent

from agent.application_service.design.executor import (
    create_application_service_executor,
)
from agent.factory import AgentBuildSpec, build_agent
from core.behavior_mode import allows_mutations, normalize_behavior_mode
from core.llm_config import ResolvedLlmConfig
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="ApplicationServiceDesigner",
        agent_kind="application_service_design_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_application_service_designer(
    checkpointer,
    store,
    *,
    llm: ResolvedLlmConfig | None = None,
    behavior_mode: str = "agent",
):
    resolved = llm or ResolvedLlmConfig.from_request()
    mode = normalize_behavior_mode(behavior_mode)
    subagents: list[CompiledSubAgent] = []

    if allows_mutations(mode):
        executor = await create_application_service_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
        )
        subagents.append(
            CompiledSubAgent(
                name="applicationServiceExecutor",
                description=(
                    "mutation داخل ApplicationService موجود: DTO، Enum، CodeFlow، binding و "
                    "فراخوانی سرویس سیستمی. applicationServiceId را از brief بگیر و "
                    "پس از هر mutation گراف تازه backend را مبنا قرار بده."
                ),
                runnable=executor,
            )
        )

    return await build_agent(
        _spec(resolved),
        checkpointer,
        store,
        subagents=subagents or None,
        behavior_mode=mode,
    )
