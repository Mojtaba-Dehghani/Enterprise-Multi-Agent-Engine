"""Design System orchestrator — create/edit Design Systems, link to apps."""
from __future__ import annotations

from deepagents import CompiledSubAgent

from agent.design_system.executor import create_design_system_executor
from agent.factory import AgentBuildSpec, build_agent
from core.llm_config import ResolvedLlmConfig
from core.behavior_mode import allows_mutations, normalize_behavior_mode
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="DesignSystemDesigner",
        agent_kind="design_system_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_design_system_designer(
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
        design_system_executor = await create_design_system_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
        )
        subagents.append(
            CompiledSubAgent(
                name="designSystemExecutor",
                description=(
                    "mutation روی Design System: create/update/delete سیستم، "
                    "رنگ‌های Custom، ویرایش light/dark رنگ‌های Main، variantهای المان "
                    "(Submit/Cancel و …)، و لینک به اپ با update_app_setting(designSystemGuid). "
                    "بعد از create_design_system شناسه guid را برگردان."
                ),
                runnable=design_system_executor,
            )
        )

    return await build_agent(
        _spec(resolved),
        checkpointer,
        store,
        subagents=subagents or None,
        behavior_mode=mode,
    )
