"""Workflow orchestrator — delegates process mutations to workflowExecutor."""
from __future__ import annotations

from deepagents import CompiledSubAgent

from agent.factory import AgentBuildSpec, build_agent
from agent.workflow.executor import create_workflow_executor
from core.llm_config import ResolvedLlmConfig
from core.behavior_mode import allows_mutations, normalize_behavior_mode
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="WorkflowDesigner",
        agent_kind="workflow_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_workflow_designer(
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
        workflow_executor = await create_workflow_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
        )
        subagents.append(
            CompiledSubAgent(
                name="workflowExecutor",
                description=(
                    "mutation روی فرایند (Workflow): create_workflow و import BPMN. "
                    "boundedContextId الزامی است. بعد از create_workflow شناسه guid فرایند را برگردان."
                ),
                runnable=workflow_executor,
            )
        )

    return await build_agent(
        _spec(resolved),
        checkpointer,
        store,
        subagents=subagents or None,
        behavior_mode=mode,
    )
