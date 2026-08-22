"""API orchestrator — discover services, delegate writes/imports to the executor."""
from __future__ import annotations

from deepagents import CompiledSubAgent

from agent.api.executor import create_api_executor
from agent.factory import AgentBuildSpec, build_agent
from core.llm_config import ResolvedLlmConfig
from core.behavior_mode import allows_mutations, normalize_behavior_mode
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="ApiDesigner",
        agent_kind="api_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_api_designer(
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
        api_executor = await create_api_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
        )
        subagents.append(
            CompiledSubAgent(
                name="apiExecutor",
                description=(
                    "mutation سرویس‌های بکند (API): create_api/update_api/"
                    "delete_api و import_swagger برای درون‌ریزی دسته‌ای از OpenAPI 3. "
                    "بعد از ساخت، شناسه guid سرویس را برگردان."
                ),
                runnable=api_executor,
            )
        )

    return await build_agent(
        _spec(resolved),
        checkpointer,
        store,
        subagents=subagents or None,
        behavior_mode=mode,
    )
