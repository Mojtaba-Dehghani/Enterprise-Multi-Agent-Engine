"""API group orchestrator — API Group and ApplicationService delegation."""
from __future__ import annotations

from deepagents import CompiledSubAgent

from agent.application_service.create.orchestrator import (
    create_application_service_create_designer,
)
from agent.api_group.executor import create_api_group_executor
from agent.factory import AgentBuildSpec, build_agent
from core.llm_config import ResolvedLlmConfig
from core.behavior_mode import allows_mutations, normalize_behavior_mode
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="ApiGroupDesigner",
        agent_kind="api_group_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_api_group_designer(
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
        api_group_executor = await create_api_group_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
        )
        subagents.append(
            CompiledSubAgent(
                name="apiGroupExecutor",
                description=(
                    "mutation روی گروه عملیات (API Group): "
                    "create_api_group/update_api_group/delete_api_group. "
                    "boundedContextId الزامی است. بعد از create_api_group شناسه guid را برگردان."
                ),
                runnable=api_group_executor,
            )
        )

    application_service_create_designer = await create_application_service_create_designer(
        checkpointer=checkpointer,
        store=store,
        llm=resolved,
        behavior_mode=mode,
    )
    subagents.append(
        CompiledSubAgent(
            name="applicationServiceCreateDesigner",
            description=(
                "ساخت ApplicationService عمومی داخل یک API Group و سپس طراحی داخل آن. "
                "apiGroupId را در brief بگذار؛ Agent ساخت، ادامه طراحی را "
                "به Agent داخلی واگذار می‌کند."
            ),
            runnable=application_service_create_designer,
        )
    )

    return await build_agent(
        _spec(resolved),
        checkpointer,
        store,
        subagents=subagents or None,
        behavior_mode=mode,
    )
