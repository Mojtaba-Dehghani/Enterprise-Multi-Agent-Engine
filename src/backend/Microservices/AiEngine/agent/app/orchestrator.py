"""App orchestrator — create/edit the App entity, delegate component creation."""
from __future__ import annotations

from deepagents import CompiledSubAgent

from agent.api.orchestrator import create_api_designer
from agent.app.executor import create_app_executor
from agent.component.create.orchestrator import create_component_create_designer
from agent.factory import AgentBuildSpec, build_agent
from core.llm_config import ResolvedLlmConfig
from core.behavior_mode import allows_mutations, normalize_behavior_mode
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="AppDesigner",
        agent_kind="app_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_app_designer(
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
        app_executor = await create_app_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
        )
        subagents.append(
            CompiledSubAgent(
                name="appExecutor",
                description=(
                    "mutation سطح اپ روی موجودیت App: create_app/update_app، "
                    "تنظیمات (update_app_setting) و صفحه پیش‌فرض (update_app_default_page). "
                    "بعد از create_app شناسه guid اپ را برگردان."
                ),
                runnable=app_executor,
            )
        )

    component_create_designer = await create_component_create_designer(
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
                name="componentCreateDesigner",
                description=(
                    "ساخت و مدیریت داخل یک اپ موجود: page، layout، کاتالوگ component و طراحی UI داخل کامپوننت‌ها. "
                    "همیشه پس از داشتن guid اپ، ادامهٔ ساخت را به این subagent بسپار."
                ),
                runnable=component_create_designer,
            ),
            CompiledSubAgent(
                name="apiDesigner",
                description=(
                    "ساخت/ویرایش/حذف APIهای بکند و درون‌ریزی از فایل OpenAPI 3 (swagger). "
                    "هر وقت کاربر می‌خواهد API بسازد یا swagger وارد کند، این subagent را صدا بزن."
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
