"""Product orchestrator — create/edit products, delegate app building."""
from __future__ import annotations

from deepagents import CompiledSubAgent

from agent.app.orchestrator import create_app_designer
from agent.factory import AgentBuildSpec, build_agent
from agent.microservice.orchestrator import create_microservice_designer
from agent.product.executor import create_product_executor
from core.llm_config import ResolvedLlmConfig
from core.behavior_mode import allows_mutations, normalize_behavior_mode
import settings


def _spec(llm: ResolvedLlmConfig) -> AgentBuildSpec:
    return AgentBuildSpec(
        name="ProductDesigner",
        agent_kind="product_ui",
        model=llm.model,
        temperature=settings.LLM_TEMPERATURE,
        base_url=llm.base_url,
        api_key=llm.api_key,
    )


async def create_product_designer(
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
        product_executor = await create_product_executor(
            checkpointer=checkpointer,
            store=store,
            llm=resolved,
        )
        subagents.append(
            CompiledSubAgent(
                name="productExecutor",
                description=(
                    "mutation سطح KCS روی موجودیت Product: create_product/update_product/delete_product. "
                    "create_product به projectGuid نیاز دارد. بعد از create_product شناسه guid محصول را برگردان."
                ),
                runnable=product_executor,
            )
        )

    app_designer = await create_app_designer(
        checkpointer=checkpointer,
        store=store,
        llm=resolved,
        behavior_mode=mode,
    )
    microservice_designer = await create_microservice_designer(
        checkpointer=checkpointer,
        store=store,
        llm=resolved,
        behavior_mode=mode,
    )
    subagents.extend(
        [
            CompiledSubAgent(
                name="appDesigner",
                description=(
                    "ساخت و مدیریت App داخل workspace: create_app/update_app، تنظیمات اپ، "
                    "و ادامهٔ ساخت داخل اپ (page، layout، component، API). "
                    "وقتی کاربر می‌خواهد اپ بسازد یا داخل اپ کار کند، این subagent را صدا بزن."
                ),
                runnable=app_designer,
            ),
            CompiledSubAgent(
                name="microserviceDesigner",
                description=(
                    "ساخت و مدیریت میکروسرویس EntityDesigner داخل محصول: "
                    "microservice، bounded context، entity، api group و ApplicationService. "
                    "وقتی کاربر می‌خواهد میکروسرویس یا مدل دامنه بسازد، projectGuid/product guid را در brief بگذار."
                ),
                runnable=microservice_designer,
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
