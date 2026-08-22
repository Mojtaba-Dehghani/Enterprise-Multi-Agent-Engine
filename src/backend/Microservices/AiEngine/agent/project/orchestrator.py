"""Project orchestrator — create/edit workspace projects, delegate to products."""
from __future__ import annotations

from deepagents import CompiledSubAgent

from agent.factory import AgentBuildSpec, build_agent
from agent.product.orchestrator import create_product_designer
from agent.project.executor import create_project_executor
from core.llm_config import ResolvedLlmConfig
from core.behavior_mode import allows_mutations, normalize_behavior_mode
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="ProjectDesigner",
        agent_kind="project_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_project_designer(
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
        project_executor = await create_project_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
        )
        subagents.append(
            CompiledSubAgent(
                name="projectExecutor",
                description=(
                    "mutation سطح workspace روی موجودیت Project: create_project/update_project. "
                    "بعد از create_project شناسه guid پروژه را برگردان."
                ),
                runnable=project_executor,
            )
        )

    product_designer = await create_product_designer(
        checkpointer=checkpointer,
        store=store,
        llm=resolved,
        behavior_mode=mode,
    )
    subagents.append(
        CompiledSubAgent(
            name="productDesigner",
            description=(
                "ساخت و مدیریت Product داخل یک Project: create_product/update_product/delete_product "
                "و سپس ساخت App و ادامهٔ کار داخل اپ. "
                "همیشه پس از داشتن guid پروژه، ادامه را به این subagent بسپار و projectGuid را در brief بگذار."
            ),
            runnable=product_designer,
        )
    )

    return await build_agent(
        _spec(resolved),
        checkpointer,
        store,
        subagents=subagents or None,
        behavior_mode=mode,
    )
