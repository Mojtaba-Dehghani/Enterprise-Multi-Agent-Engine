"""Component-create orchestrator — catalog work, delegate in-component design."""
from __future__ import annotations

from deepagents import CompiledSubAgent

from agent.api.orchestrator import create_api_designer
from agent.component.create.executor import create_component_create_executor
from agent.component.design.orchestrator import create_component_designer
from agent.factory import AgentBuildSpec, build_agent
from core.llm_config import ResolvedLlmConfig
from core.behavior_mode import allows_mutations, normalize_behavior_mode
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="ComponentCreateDesigner",
        agent_kind="component_create_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_component_create_designer(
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
        create_executor = await create_component_create_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
        )
        subagents.append(
            CompiledSubAgent(
                name="componentCreateExecutor",
                description=(
                    "mutation کاتالوگ: ایجاد/حذف/ویرایش page، layout و component در اپ. "
                    "بعد از create_component شناسه guid را برگردان."
                ),
                runnable=create_executor,
            )
        )

    component_designer = await create_component_designer(
        checkpointer=checkpointer,
        store=store,
        llm=resolved,
        behavior_mode=mode,
    )
    api_designer = await create_api_designer(
        checkpointer=checkpointer,
        store=store,
        llm=resolved,
        behavior_mode=mode,
    )
    subagents.extend(
        [
            CompiledSubAgent(
                name="componentDesigner",
                description=(
                    "طراحی UI داخل یک کامپوننت موجود: درخت element، state، property و event. "
                    "همیشه component guid را در دستور بده."
                ),
                runnable=component_designer,
            ),
            CompiledSubAgent(
                name="apiDesigner",
                description=(
                    "ساخت/ویرایش/حذف APIهای بکند و درون‌ریزی از فایل OpenAPI 3 (swagger). "
                    "هر وقت لازم است هم‌زمان با ساخت کامپوننت یک API ساخته یا وارد شود، این subagent را صدا بزن."
                ),
                runnable=api_designer,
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
