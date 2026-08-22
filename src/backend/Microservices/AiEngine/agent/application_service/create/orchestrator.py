"""ApplicationService create orchestrator — catalog lifecycle and design delegation."""
from __future__ import annotations

from deepagents import CompiledSubAgent

from agent.application_service.create.executor import (
    create_application_service_create_executor,
)
from agent.application_service.design.orchestrator import (
    create_application_service_designer,
)
from agent.factory import AgentBuildSpec, build_agent
from core.behavior_mode import allows_mutations, normalize_behavior_mode
from core.llm_config import ResolvedLlmConfig
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="ApplicationServiceCreateDesigner",
        agent_kind="application_service_create_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_application_service_create_designer(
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
        create_executor = await create_application_service_create_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
        )
        subagents.append(
            CompiledSubAgent(
                name="applicationServiceCreateExecutor",
                description=(
                    "ساخت، ویرایش مشخصات و حذف ApplicationService در کاتالوگ. "
                    "برای نوع موجودیت‌محور entityId و برای نوع عمومی apiGroupId را در brief بگذار؛ "
                    "بعد از ساخت، guid سرویس را برگردان."
                ),
                runnable=create_executor,
            )
        )

    application_service_designer = await create_application_service_designer(
        checkpointer=checkpointer,
        store=store,
        llm=resolved,
        behavior_mode=mode,
    )
    subagents.append(
        CompiledSubAgent(
            name="applicationServiceDesigner",
            description=(
                "طراحی داخل یک ApplicationService موجود: DTO، Enum، CodeFlow، "
                "value binding و فراخوانی سرویس‌های سیستمی. "
                "همیشه applicationServiceId را در brief بگذار."
            ),
            runnable=application_service_designer,
        )
    )

    return await build_agent(
        _spec(resolved),
        checkpointer,
        store,
        subagents=subagents or None,
        behavior_mode=mode,
    )
