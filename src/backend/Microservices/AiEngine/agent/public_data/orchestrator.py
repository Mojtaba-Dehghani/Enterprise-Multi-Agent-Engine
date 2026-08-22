"""سازنده دستیار مدیر (Orchestrator) برای داده‌های عمومی (App Store)."""
from __future__ import annotations
from typing import Any

from deepagents import CompiledSubAgent
from agent.factory import AgentBuildSpec, build_agent
from core.llm_config import ResolvedLlmConfig
from core.behavior_mode import allows_mutations, normalize_behavior_mode
import settings

# ایمپورت کردن مجری (Executor) از فایل جدید
from agent.public_data.executor import create_public_data_executor

def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="public_data_orchestrator",
        agent_kind="public_data_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )

async def create_public_data_designer(
    checkpointer: Any,
    store: Any,
    *,
    llm: ResolvedLlmConfig | None = None,
    behavior_mode: str = "agent",
):
    resolved = llm or ResolvedLlmConfig.from_request()
    mode = normalize_behavior_mode(behavior_mode)
    subagents: list[CompiledSubAgent] = []

    # ساب‌ایجنتِ مجری فقط زمانی اضافه می‌شود که اجازه تغییرات (Mutation) داشته باشیم
    if allows_mutations(mode):
        executor = await create_public_data_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
            behavior_mode=mode,
        )
        
        # قرار دادن ایجنت در پکیجِ CompiledSubAgent به همراه نام و توضیحات
        subagents.append(
            CompiledSubAgent(
                name="publicDataExecutor",
                description=(
                    "انجام عملیات ایجاد، ویرایش و حذف روی داده‌های عمومی (App Store). "
                    "از این ساب‌ایجنت برای ساخت موجودیت‌های جدید، افزودن Propertyها (فیلدها) "
                    "و متدها برای داده‌های عمومی استفاده کن."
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