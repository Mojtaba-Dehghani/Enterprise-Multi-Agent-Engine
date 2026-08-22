"""وابستگی‌های مشترک API — دیتابیس و cache agent."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Any

import settings
from core.agent_logging import progress
from agent.public_data.orchestrator import create_public_data_designer
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres.aio import AsyncPostgresStore
from psycopg_pool import AsyncConnectionPool
from agent.api.orchestrator import create_api_designer
from agent.api_group.orchestrator import create_api_group_designer
from agent.app.orchestrator import create_app_designer
from agent.bounded_context.orchestrator import create_bounded_context_designer
from agent.case_type.orchestrator import create_case_type_designer
from agent.component.code_assistant import create_component_code_assistant
from agent.component.create.orchestrator import create_component_create_designer
from agent.component.design.orchestrator import create_component_designer
from agent.design_system.orchestrator import create_design_system_designer
from agent.entity.orchestrator import create_entity_designer
from agent.microservice.orchestrator import create_microservice_designer
from agent.application_service.create.orchestrator import (
    create_application_service_create_designer,
)
from agent.application_service.design.orchestrator import (
    create_application_service_designer,
)
from agent.product.orchestrator import create_product_designer
from agent.project.orchestrator import create_project_designer
from agent.workflow.orchestrator import create_workflow_designer
from core.llm_config import ResolvedLlmConfig
from core.behavior_mode import agent_cache_key, normalize_behavior_mode

pool: AsyncConnectionPool | None = None
checkpointer: Any = None
store: Any = None

_public_data_designer: Any = None
_public_data_designers_by_llm: dict[str, Any] = {}

_app_designer: Any = None
_design_system_designer: Any = None
_project_designer: Any = None
_product_designer: Any = None
_component_create_designer: Any = None
_component_design_designer: Any = None
_component_code_assistant: Any = None
_api_designer: Any = None
_microservice_designer: Any = None
_bounded_context_designer: Any = None
_entity_designer: Any = None
_api_group_designer: Any = None
_application_service_create_designer: Any = None
_application_service_design_designer: Any = None
_workflow_designer: Any = None
_case_type_designer: Any = None
_app_designers_by_llm: dict[str, Any] = {}
_design_system_designers_by_llm: dict[str, Any] = {}
_project_designers_by_llm: dict[str, Any] = {}
_product_designers_by_llm: dict[str, Any] = {}
_component_create_designers_by_llm: dict[str, Any] = {}
_component_design_designers_by_llm: dict[str, Any] = {}
_component_code_assistants_by_llm: dict[str, Any] = {}
_api_designers_by_llm: dict[str, Any] = {}
_microservice_designers_by_llm: dict[str, Any] = {}
_bounded_context_designers_by_llm: dict[str, Any] = {}
_entity_designers_by_llm: dict[str, Any] = {}
_api_group_designers_by_llm: dict[str, Any] = {}
_application_service_create_designers_by_llm: dict[str, Any] = {}
_application_service_design_designers_by_llm: dict[str, Any] = {}
_workflow_designers_by_llm: dict[str, Any] = {}
_case_type_designers_by_llm: dict[str, Any] = {}
_agent_lock = asyncio.Lock()


@asynccontextmanager
async def db_lifespan():
    """همان رفتار قبلی: Postgres pool یا fallback به MemorySaver."""
    global pool, checkpointer, store
    try:
        async with AsyncConnectionPool(
            conninfo=settings.DATABASE_URL,
            min_size=settings.DB_POOL_MIN_SIZE,
            max_size=settings.DB_POOL_MAX_SIZE,
            kwargs={"autocommit": True},
        ) as active_pool:
            pool = active_pool
            checkpointer = AsyncPostgresSaver(pool)
            store = AsyncPostgresStore(pool)
            await checkpointer.setup()
            await store.setup()
            progress("Database connection established")
            yield
    except Exception as e:
        progress(f"Database connection failed: {e}")
        checkpointer = MemorySaver()
        store = None
        progress("Using MemorySaver fallback")
        yield
    finally:
        reset_agents()


def reset_agents() -> None:
    global pool, checkpointer, store
    global _app_designer, _design_system_designer, _project_designer, _product_designer, _component_create_designer, _component_design_designer, _component_code_assistant
    global _api_designer, _microservice_designer
    global _bounded_context_designer, _entity_designer, _api_group_designer
    global _application_service_create_designer, _application_service_design_designer
    global _workflow_designer, _case_type_designer
    global _app_designers_by_llm, _design_system_designers_by_llm, _project_designers_by_llm, _product_designers_by_llm
    global _component_create_designers_by_llm
    global _component_design_designers_by_llm, _component_code_assistants_by_llm
    global _api_designers_by_llm
    global _microservice_designers_by_llm
    global _bounded_context_designers_by_llm, _entity_designers_by_llm
    global _api_group_designers_by_llm
    global _application_service_create_designers_by_llm
    global _application_service_design_designers_by_llm
    global _workflow_designers_by_llm, _case_type_designers_by_llm
    pool = None
    checkpointer = None
    store = None
    _app_designer = None
    _design_system_designer = None
    _project_designer = None
    _product_designer = None
    _component_create_designer = None
    _component_design_designer = None
    _component_code_assistant = None
    _api_designer = None
    _microservice_designer = None
    _bounded_context_designer = None
    _entity_designer = None
    _api_group_designer = None
    _application_service_create_designer = None
    _application_service_design_designer = None

    _public_data_designer = None
    _public_data_designers_by_llm = {}

    _workflow_designer = None
    _case_type_designer = None
    _app_designers_by_llm = {}
    _design_system_designers_by_llm = {}
    _project_designers_by_llm = {}
    _product_designers_by_llm = {}
    _component_create_designers_by_llm = {}
    _component_design_designers_by_llm = {}
    _component_code_assistants_by_llm = {}
    _api_designers_by_llm = {}
    _microservice_designers_by_llm = {}
    _bounded_context_designers_by_llm = {}
    _entity_designers_by_llm = {}
    _api_group_designers_by_llm = {}
    _application_service_create_designers_by_llm = {}
    _application_service_design_designers_by_llm = {}
    _workflow_designers_by_llm = {}
    _case_type_designers_by_llm = {}


async def get_app_designer(llm: ResolvedLlmConfig | None = None, *, behavior_mode: str = "agent"):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_app_designer()
    return await _get_app_designer_for(resolved, mode)


async def get_design_system_designer(llm: ResolvedLlmConfig | None = None, *, behavior_mode: str = "agent"):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_design_system_designer()
    return await _get_design_system_designer_for(resolved, mode)


async def get_project_designer(llm: ResolvedLlmConfig | None = None, *, behavior_mode: str = "agent"):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_project_designer()
    return await _get_project_designer_for(resolved, mode)


async def get_product_designer(llm: ResolvedLlmConfig | None = None, *, behavior_mode: str = "agent"):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_product_designer()
    return await _get_product_designer_for(resolved, mode)


async def get_component_create_designer(llm: ResolvedLlmConfig | None = None, *, behavior_mode: str = "agent"):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_component_create_designer()
    return await _get_component_create_designer_for(resolved, mode)


async def get_component_design_designer(llm: ResolvedLlmConfig | None = None, *, behavior_mode: str = "agent"):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_component_design_designer()
    return await _get_component_design_designer_for(resolved, mode)


async def get_component_code_assistant(llm: ResolvedLlmConfig | None = None, *, behavior_mode: str = "agent"):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_component_code_assistant()
    return await _get_component_code_assistant_for(resolved, mode)


async def get_api_designer(llm: ResolvedLlmConfig | None = None, *, behavior_mode: str = "agent"):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_api_designer()
    return await _get_api_designer_for(resolved, mode)


async def get_microservice_designer(llm: ResolvedLlmConfig | None = None, *, behavior_mode: str = "agent"):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_microservice_designer()
    return await _get_microservice_designer_for(resolved, mode)


async def get_bounded_context_designer(llm: ResolvedLlmConfig | None = None, *, behavior_mode: str = "agent"):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_bounded_context_designer()
    return await _get_bounded_context_designer_for(resolved, mode)


async def get_entity_designer(llm: ResolvedLlmConfig | None = None, *, behavior_mode: str = "agent"):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_entity_designer()
    return await _get_entity_designer_for(resolved, mode)


async def get_api_group_designer(llm: ResolvedLlmConfig | None = None, *, behavior_mode: str = "agent"):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_api_group_designer()
    return await _get_api_group_designer_for(resolved, mode)


async def get_application_service_create_designer(
    llm: ResolvedLlmConfig | None = None,
    *,
    behavior_mode: str = "agent",
):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_application_service_create_designer()
    return await _get_application_service_create_designer_for(resolved, mode)


async def get_application_service_design_designer(
    llm: ResolvedLlmConfig | None = None,
    *,
    behavior_mode: str = "agent",
):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_application_service_design_designer()
    return await _get_application_service_design_designer_for(resolved, mode)

async def get_workflow_designer(llm: ResolvedLlmConfig | None = None, *, behavior_mode: str = "agent"):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_workflow_designer()
    return await _get_workflow_designer_for(resolved, mode)


async def get_case_type_designer(llm: ResolvedLlmConfig | None = None, *, behavior_mode: str = "agent"):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_case_type_designer()
    return await _get_case_type_designer_for(resolved, mode)

async def get_public_data_designer(llm: ResolvedLlmConfig | None = None, *, behavior_mode: str = "agent"):
    mode = normalize_behavior_mode(behavior_mode)
    resolved = llm or ResolvedLlmConfig.from_request()
    if resolved.is_default() and mode == "agent":
        return await _get_default_public_data_designer()
    return await _get_public_data_designer_for(resolved, mode)

async def _get_default_app_designer():
    global _app_designer
    if _app_designer is not None:
        return _app_designer
    async with _agent_lock:
        if _app_designer is None:
            _app_designer = await create_app_designer(checkpointer, store)
    return _app_designer

async def _get_default_design_system_designer():
    global _design_system_designer
    if _design_system_designer is not None:
        return _design_system_designer
    async with _agent_lock:
        if _design_system_designer is None:
            _design_system_designer = await create_design_system_designer(
                checkpointer, store
            )
    return _design_system_designer

async def _get_default_project_designer():
    global _project_designer
    if _project_designer is not None:
        return _project_designer
    async with _agent_lock:
        if _project_designer is None:
            _project_designer = await create_project_designer(checkpointer, store)
    return _project_designer

async def _get_default_product_designer():
    global _product_designer
    if _product_designer is not None:
        return _product_designer
    async with _agent_lock:
        if _product_designer is None:
            _product_designer = await create_product_designer(checkpointer, store)
    return _product_designer

async def _get_default_component_create_designer():
    global _component_create_designer
    if _component_create_designer is not None:
        return _component_create_designer
    async with _agent_lock:
        if _component_create_designer is None:
            _component_create_designer = await create_component_create_designer(
                checkpointer, store
            )
    return _component_create_designer

async def _get_default_component_design_designer():
    global _component_design_designer
    if _component_design_designer is not None:
        return _component_design_designer
    async with _agent_lock:
        if _component_design_designer is None:
            _component_design_designer = await create_component_designer(
                checkpointer, store
            )
    return _component_design_designer

async def _get_default_component_code_assistant():
    global _component_code_assistant
    if _component_code_assistant is not None:
        return _component_code_assistant
    async with _agent_lock:
        if _component_code_assistant is None:
            _component_code_assistant = await create_component_code_assistant(
                checkpointer, store
            )
    return _component_code_assistant

async def _get_default_api_designer():
    global _api_designer
    if _api_designer is not None:
        return _api_designer
    async with _agent_lock:
        if _api_designer is None:
            _api_designer = await create_api_designer(checkpointer, store)
    return _api_designer

async def _get_default_microservice_designer():
    global _microservice_designer
    if _microservice_designer is not None:
        return _microservice_designer
    async with _agent_lock:
        if _microservice_designer is None:
            _microservice_designer = await create_microservice_designer(
                checkpointer, store
            )
    return _microservice_designer

async def _get_default_bounded_context_designer():
    global _bounded_context_designer
    if _bounded_context_designer is not None:
        return _bounded_context_designer
    async with _agent_lock:
        if _bounded_context_designer is None:
            _bounded_context_designer = await create_bounded_context_designer(
                checkpointer, store
            )
    return _bounded_context_designer

async def _get_default_entity_designer():
    global _entity_designer
    if _entity_designer is not None:
        return _entity_designer
    async with _agent_lock:
        if _entity_designer is None:
            _entity_designer = await create_entity_designer(checkpointer, store)
    return _entity_designer

async def _get_default_api_group_designer():
    global _api_group_designer
    if _api_group_designer is not None:
        return _api_group_designer
    async with _agent_lock:
        if _api_group_designer is None:
            _api_group_designer = await create_api_group_designer(checkpointer, store)
    return _api_group_designer

async def _get_default_application_service_create_designer():
    global _application_service_create_designer
    if _application_service_create_designer is not None:
        return _application_service_create_designer
    async with _agent_lock:
        if _application_service_create_designer is None:
            _application_service_create_designer = await create_application_service_create_designer(
                checkpointer, store
            )
    return _application_service_create_designer

async def _get_default_application_service_design_designer():
    global _application_service_design_designer
    if _application_service_design_designer is not None:
        return _application_service_design_designer
    async with _agent_lock:
        if _application_service_design_designer is None:
            _application_service_design_designer = await create_application_service_designer(
                checkpointer, store
            )
    return _application_service_design_designer

async def _get_default_workflow_designer():
    global _workflow_designer
    if _workflow_designer is not None:
        return _workflow_designer
    async with _agent_lock:
        if _workflow_designer is None:
            _workflow_designer = await create_workflow_designer(checkpointer, store)
    return _workflow_designer

async def _get_default_case_type_designer():
    global _case_type_designer
    if _case_type_designer is not None:
        return _case_type_designer
    async with _agent_lock:
        if _case_type_designer is None:
            _case_type_designer = await create_case_type_designer(checkpointer, store)
    return _case_type_designer

async def _get_app_designer_for(llm: ResolvedLlmConfig, behavior_mode: str = "agent"):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _app_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _app_designers_by_llm.get(key)
        if cached is None:
            cached = await create_app_designer(checkpointer, store, llm=llm, behavior_mode=behavior_mode)
            _app_designers_by_llm[key] = cached
    return cached

async def _get_design_system_designer_for(llm: ResolvedLlmConfig, behavior_mode: str = "agent"):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _design_system_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _design_system_designers_by_llm.get(key)
        if cached is None:
            cached = await create_design_system_designer(
                checkpointer, store, llm=llm, behavior_mode=behavior_mode
            )
            _design_system_designers_by_llm[key] = cached
    return cached

async def _get_project_designer_for(llm: ResolvedLlmConfig, behavior_mode: str = "agent"):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _project_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _project_designers_by_llm.get(key)
        if cached is None:
            cached = await create_project_designer(checkpointer, store, llm=llm, behavior_mode=behavior_mode)
            _project_designers_by_llm[key] = cached
    return cached

async def _get_product_designer_for(llm: ResolvedLlmConfig, behavior_mode: str = "agent"):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _product_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _product_designers_by_llm.get(key)
        if cached is None:
            cached = await create_product_designer(checkpointer, store, llm=llm, behavior_mode=behavior_mode)
            _product_designers_by_llm[key] = cached
    return cached

async def _get_component_create_designer_for(llm: ResolvedLlmConfig, behavior_mode: str = "agent"):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _component_create_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _component_create_designers_by_llm.get(key)
        if cached is None:
            cached = await create_component_create_designer(
                checkpointer, store, llm=llm, behavior_mode=behavior_mode
            )
            _component_create_designers_by_llm[key] = cached
    return cached

async def _get_component_design_designer_for(llm: ResolvedLlmConfig, behavior_mode: str = "agent"):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _component_design_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _component_design_designers_by_llm.get(key)
        if cached is None:
            cached = await create_component_designer(checkpointer, store, llm=llm, behavior_mode=behavior_mode)
            _component_design_designers_by_llm[key] = cached
    return cached

async def _get_component_code_assistant_for(llm: ResolvedLlmConfig, behavior_mode: str = "agent"):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _component_code_assistants_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _component_code_assistants_by_llm.get(key)
        if cached is None:
            cached = await create_component_code_assistant(
                checkpointer, store, llm=llm, behavior_mode=behavior_mode
            )
            _component_code_assistants_by_llm[key] = cached
    return cached

async def _get_api_designer_for(llm: ResolvedLlmConfig, behavior_mode: str = "agent"):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _api_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _api_designers_by_llm.get(key)
        if cached is None:
            cached = await create_api_designer(checkpointer, store, llm=llm, behavior_mode=behavior_mode)
            _api_designers_by_llm[key] = cached
    return cached

async def _get_microservice_designer_for(llm: ResolvedLlmConfig, behavior_mode: str = "agent"):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _microservice_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _microservice_designers_by_llm.get(key)
        if cached is None:
            cached = await create_microservice_designer(checkpointer, store, llm=llm, behavior_mode=behavior_mode)
            _microservice_designers_by_llm[key] = cached
    return cached

async def _get_bounded_context_designer_for(llm: ResolvedLlmConfig, behavior_mode: str = "agent"):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _bounded_context_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _bounded_context_designers_by_llm.get(key)
        if cached is None:
            cached = await create_bounded_context_designer(
                checkpointer, store, llm=llm, behavior_mode=behavior_mode
            )
            _bounded_context_designers_by_llm[key] = cached
    return cached


async def _get_entity_designer_for(llm: ResolvedLlmConfig, behavior_mode: str = "agent"):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _entity_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _entity_designers_by_llm.get(key)
        if cached is None:
            cached = await create_entity_designer(checkpointer, store, llm=llm, behavior_mode=behavior_mode)
            _entity_designers_by_llm[key] = cached
    return cached


async def _get_api_group_designer_for(llm: ResolvedLlmConfig, behavior_mode: str = "agent"):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _api_group_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _api_group_designers_by_llm.get(key)
        if cached is None:
            cached = await create_api_group_designer(checkpointer, store, llm=llm, behavior_mode=behavior_mode)
            _api_group_designers_by_llm[key] = cached
    return cached


async def _get_application_service_create_designer_for(
    llm: ResolvedLlmConfig,
    behavior_mode: str = "agent",
):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _application_service_create_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _application_service_create_designers_by_llm.get(key)
        if cached is None:
            cached = await create_application_service_create_designer(
                checkpointer, store, llm=llm, behavior_mode=behavior_mode
            )
            _application_service_create_designers_by_llm[key] = cached
    return cached

async def _get_application_service_design_designer_for(
    llm: ResolvedLlmConfig,
    behavior_mode: str = "agent",
):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _application_service_design_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _application_service_design_designers_by_llm.get(key)
        if cached is None:
            cached = await create_application_service_designer(
                checkpointer, store, llm=llm, behavior_mode=behavior_mode
            )
            _application_service_design_designers_by_llm[key] = cached
    return cached


async def _get_workflow_designer_for(llm: ResolvedLlmConfig, behavior_mode: str = "agent"):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _workflow_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _workflow_designers_by_llm.get(key)
        if cached is None:
            cached = await create_workflow_designer(checkpointer, store, llm=llm, behavior_mode=behavior_mode)
            _workflow_designers_by_llm[key] = cached
    return cached


async def _get_case_type_designer_for(llm: ResolvedLlmConfig, behavior_mode: str = "agent"):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _case_type_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _case_type_designers_by_llm.get(key)
        if cached is None:
            cached = await create_case_type_designer(checkpointer, store, llm=llm, behavior_mode=behavior_mode)
            _case_type_designers_by_llm[key] = cached
    return cached

async def _get_default_public_data_designer():
    global _public_data_designer
    if _public_data_designer is not None:
        return _public_data_designer
    async with _agent_lock:
        if _public_data_designer is None:
            _public_data_designer = await create_public_data_designer(checkpointer, store)
    return _public_data_designer

async def _get_public_data_designer_for(llm: ResolvedLlmConfig, behavior_mode: str = "agent"):
    key = agent_cache_key(llm.cache_key(), behavior_mode)
    cached = _public_data_designers_by_llm.get(key)
    if cached is not None:
        return cached
    async with _agent_lock:
        cached = _public_data_designers_by_llm.get(key)
        if cached is None:
            cached = await create_public_data_designer(checkpointer, store, llm=llm, behavior_mode=behavior_mode)
            _public_data_designers_by_llm[key] = cached
    return cached