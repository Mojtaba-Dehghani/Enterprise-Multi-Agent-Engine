"""Entity orchestrator — delegates entity mutations to entityExecutor."""
from __future__ import annotations

from deepagents import CompiledSubAgent

from agent.application_service.create.orchestrator import (
    create_application_service_create_designer,
)
from agent.entity.executor import create_entity_executor
from agent.factory import AgentBuildSpec, build_agent
from core.llm_config import ResolvedLlmConfig
from core.behavior_mode import allows_mutations, normalize_behavior_mode
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="EntityDesigner",
        agent_kind="entity_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_entity_designer(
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
        entity_executor = await create_entity_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
        )
        subagents.append(
            CompiledSubAgent(
                name="entityExecutor",
                description=(
                    "عملیات موجودیت، ویژگی موجودیت و محدودیت ویژگی: ایجاد، ویرایش و حذف. "
                    "شناسه‌های فنی را از context یا ابزارهای خواندن پیدا کن و از کاربر نپرس. "
                    "بعد از ایجاد، guid منبع ساخته‌شده را برگردان."
                ),
                runnable=entity_executor,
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
                "ساخت ApplicationService موجودیت‌محور برای این موجودیت و سپس طراحی داخل آن. "
                "entityId را در brief بگذار؛ Agent ساخت، ادامه طراحی را "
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
