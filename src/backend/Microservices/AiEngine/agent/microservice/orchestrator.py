"""Microservice orchestrator — microservice + bounded context delegation."""
from __future__ import annotations

from deepagents import CompiledSubAgent

from agent.bounded_context.orchestrator import create_bounded_context_designer
from agent.factory import AgentBuildSpec, build_agent
from agent.microservice.executor import create_microservice_executor
from core.llm_config import ResolvedLlmConfig
from core.behavior_mode import allows_mutations, normalize_behavior_mode
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="MicroserviceDesigner",
        agent_kind="microservice_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_microservice_designer(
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
        microservice_executor = await create_microservice_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
        )
        subagents.append(
            CompiledSubAgent(
                name="microserviceExecutor",
                description=(
                    "mutation روی میکروسرویس: microservice_create/microservice_update/microservice_delete. "
                    "projectGuid (محصول) برای ساخت الزامی است. بعد از microservice_create شناسه guid را برگردان."
                ),
                runnable=microservice_executor,
            )
        )

    bounded_context_designer = await create_bounded_context_designer(
        checkpointer=checkpointer,
        store=store,
        llm=resolved,
        behavior_mode=mode,
    )
    subagents.append(
        CompiledSubAgent(
            name="boundedContextDesigner",
            description=(
                "ساخت و مدیریت حوزه کسب‌وکار، موجودیت، API Group و ApplicationService داخل یک میکروسرویس. "
                "microserviceId را در brief بگذار."
            ),
            runnable=bounded_context_designer,
        )
    )

    return await build_agent(
        _spec(resolved),
        checkpointer,
        store,
        subagents=subagents or None,
        behavior_mode=mode,
    )
