"""Bounded context orchestrator — entity, api_group, workflow, case_type."""
from __future__ import annotations

from deepagents import CompiledSubAgent

from agent.api_group.orchestrator import create_api_group_designer
from agent.bounded_context.executor import create_bounded_context_executor
from agent.case_type.orchestrator import create_case_type_designer
from agent.entity.orchestrator import create_entity_designer
from agent.factory import AgentBuildSpec, build_agent
from agent.workflow.orchestrator import create_workflow_designer
from core.llm_config import ResolvedLlmConfig
from core.behavior_mode import allows_mutations, normalize_behavior_mode
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="BoundedContextDesigner",
        agent_kind="bounded_context_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_bounded_context_designer(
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
        bounded_context_executor = await create_bounded_context_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
        )
        subagents.append(
            CompiledSubAgent(
                name="boundedContextExecutor",
                description=(
                    "mutation روی حوزه کسب‌وکار (Bounded Context): "
                    "create_bounded_context/update_bounded_context/delete_bounded_context. "
                    "microserviceId را از context یا brief بگیر و هرگز از کاربر نپرس. "
                    "بعد از create_bounded_context شناسه guid را برگردان."
                ),
                runnable=bounded_context_executor,
            )
        )

    entity_designer = await create_entity_designer(
        checkpointer=checkpointer,
        store=store,
        llm=resolved,
        behavior_mode=mode,
    )
    api_group_designer = await create_api_group_designer(
        checkpointer=checkpointer,
        store=store,
        llm=resolved,
        behavior_mode=mode,
    )
    workflow_designer = await create_workflow_designer(
        checkpointer=checkpointer,
        store=store,
        llm=resolved,
        behavior_mode=mode,
    )
    case_type_designer = await create_case_type_designer(
        checkpointer=checkpointer,
        store=store,
        llm=resolved,
        behavior_mode=mode,
    )
    subagents.extend(
        [
            CompiledSubAgent(
                name="entityDesigner",
                description=(
                    "ساخت و مدیریت موجودیت‌ها (Entity) داخل یک Bounded Context. "
                    "boundedContextId را در brief بگذار."
                ),
                runnable=entity_designer,
            ),
            CompiledSubAgent(
                name="apiGroupDesigner",
                description=(
                    "ساخت و مدیریت API Group و ApplicationServiceهای داخل آن. "
                    "boundedContextId را در brief بگذار."
                ),
                runnable=api_group_designer,
            ),
            CompiledSubAgent(
                name="workflowDesigner",
                description=(
                    "ساخت و مدیریت فرایند (Workflow) داخل یک Bounded Context. "
                    "boundedContextId و در صورت نیاز microServiceId را در brief بگذار."
                ),
                runnable=workflow_designer,
            ),
            CompiledSubAgent(
                name="caseTypeDesigner",
                description=(
                    "ساخت و مدیریت پرونده (Case Type) داخل یک Bounded Context. "
                    "در صورت نیاز mainEntityId را در brief بگذار."
                ),
                runnable=case_type_designer,
            ),
        ]
    )

    return await build_agent(
        _spec(resolved),
        checkpointer,
        store,
        subagents=subagents or None,
        behavior_mode=mode,
    )
