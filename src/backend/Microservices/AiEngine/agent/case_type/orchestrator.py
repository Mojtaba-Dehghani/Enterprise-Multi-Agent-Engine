"""Case type orchestrator — delegates case/file mutations to caseTypeExecutor."""
from __future__ import annotations

from deepagents import CompiledSubAgent

from agent.case_type.executor import create_case_type_executor
from agent.factory import AgentBuildSpec, build_agent
from core.llm_config import ResolvedLlmConfig
from core.behavior_mode import allows_mutations, normalize_behavior_mode
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="CaseTypeDesigner",
        agent_kind="case_type_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_case_type_designer(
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
        case_type_executor = await create_case_type_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
        )
        subagents.append(
            CompiledSubAgent(
                name="caseTypeExecutor",
                description=(
                    "mutation روی پرونده (Case Type): create_case_type و import CMMN. "
                    "بعد از create_case_type شناسه guid پرونده را برگردان."
                ),
                runnable=case_type_executor,
            )
        )

    return await build_agent(
        _spec(resolved),
        checkpointer,
        store,
        subagents=subagents or None,
        behavior_mode=mode,
    )
