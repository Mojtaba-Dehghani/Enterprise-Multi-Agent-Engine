"""Component-design orchestrator — UI planning with executor subagent."""
from __future__ import annotations

from deepagents import CompiledSubAgent

from agent.component.design.executor import create_component_executor
from agent.factory import AgentBuildSpec, build_agent
from core.llm_config import ResolvedLlmConfig
from core.behavior_mode import allows_mutations, normalize_behavior_mode
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="ComponentDesigner",
        agent_kind="component_design_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_component_designer(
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
        executor = await create_component_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
        )
        subagents.append(
            CompiledSubAgent(
                name="componentExecutor",
                description=(
                    "اجرای mutation داخل کامپوننت: element-server (درخت)، "
                    "component-server (state/property/متادیتا، attach API با add_api_to_component، "
                    "Javascript functions)، event-server (رویدادها)، "
                    "condition-server (شرط پیشرفته visibility/enability — "
                    "create_condition_field_from_state/_from_app_store، set_element_condition_json، "
                    "set_element_visibility_advanced_mode)، "
                    "app-store-server (داده عمومی — store/property/method و bind). "
                    "برای attach API ابتدا apiId را از list_apis بگیر یا در دستور task بده. "
                    "برای نمایش/مخفی‌سازی شرطی المان، skill advanced-condition را اجرا کن — "
                    "هرگز update_element_attrs برای visibility استفاده نکن. "
                    "برای داده عمومی skill app-store-public-data را بخوان. "
                    "فقط بعد از برنامه‌ریزی ComponentDesigner یا برای دستورات ساده mutation."
                ),
                runnable=executor,
            )
        )

    return await build_agent(
        _spec(resolved),
        checkpointer,
        store,
        subagents=subagents or None,
        behavior_mode=mode,
    )
