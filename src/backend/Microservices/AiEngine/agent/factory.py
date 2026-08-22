"""ساخت مشترک Deep Agent."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpcore
import httpx
from deepagents import CompiledSubAgent, create_deep_agent
from deepagents.backends import CompositeBackend, FilesystemBackend, StateBackend
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI
from langgraph.cache.memory import InMemoryCache

from agent.mcp_header_interceptor import ForwardRequestHeadersInterceptor
from agent.mcp_tool_policy import filter_tools
from agent.scope_tools import get_resource_scope, set_resource_scope
from agent.tool_error_middleware import surface_tool_errors
from core.agent_logging import progress
from core.behavior_mode import (
    normalize_behavior_mode,
)
import settings

_MEMORY_VPATH = "/memories/AGENTS.md"
_SKILLS_VPATH = "/skills/"

_CONTEXT_SUBDIR: dict[settings.AgentKind, str] = {
    "component_design_ui": "ComponentDesign",
    "component_design_element": "ComponentDesign",
    "component_code": "ComponentCode",
    "component_create_ui": "ComponentCreate",
    "component_create_element": "ComponentCreate",
    "project_ui": "Project",
    "project_element": "Project",
    "product_ui": "Product",
    "product_element": "Product",
    "app_ui": "App",
    "app_element": "App",
    "design_system_ui": "DesignSystem",
    "design_system_element": "DesignSystem",
    "api_ui": "Api",
    "api_element": "Api",
    "microservice_ui": "Microservice",
    "microservice_element": "Microservice",
    "bounded_context_ui": "BoundedContext",
    "bounded_context_element": "BoundedContext",
    "entity_ui": "Entity",
    "entity_element": "Entity",
    "api_group_ui": "ApiGroup",
    "api_group_element": "ApiGroup",
    "application_service_create_ui": "ApplicationService",
    "application_service_create_element": "ApplicationService",
    "application_service_design_ui": "ApplicationService",
    "application_service_design_element": "ApplicationService",
    "workflow_ui": "Workflow",
    "workflow_element": "Workflow",
    "case_type_ui": "CaseType",
    "case_type_element": "CaseType",
    ##########################
    "public_data_ui": "PublicData",
    "public_data_element": "PublicData",
    ##########################
}

_PROMPT_REL: dict[settings.AgentKind, tuple[str, str]] = {
    "component_design_ui": ("component/design", "orchestrator"),
    "component_design_element": ("component/design", "executor"),
    "component_code": ("component", "code"),
    "component_create_ui": ("component/create", "orchestrator"),
    "component_create_element": ("component/create", "executor"),
    "project_ui": ("project", "orchestrator"),
    "project_element": ("project", "executor"),
    "product_ui": ("product", "orchestrator"),
    "product_element": ("product", "executor"),
    "app_ui": ("app", "orchestrator"),
    "app_element": ("app", "executor"),
    "design_system_ui": ("design_system", "orchestrator"),
    "design_system_element": ("design_system", "executor"),
    "api_ui": ("api", "orchestrator"),
    "api_element": ("api", "executor"),
    "microservice_ui": ("microservice", "orchestrator"),
    "microservice_element": ("microservice", "executor"),
    "bounded_context_ui": ("bounded_context", "orchestrator"),
    "bounded_context_element": ("bounded_context", "executor"),
    "entity_ui": ("entity", "orchestrator"),
    "entity_element": ("entity", "executor"),
    "api_group_ui": ("api_group", "orchestrator"),
    "api_group_element": ("api_group", "executor"),
    "application_service_create_ui": ("application_service/create", "orchestrator"),
    "application_service_create_element": ("application_service/create", "executor"),
    "application_service_design_ui": ("application_service/design", "orchestrator"),
    "application_service_design_element": ("application_service/design", "executor"),
    "workflow_ui": ("workflow", "orchestrator"),
    "workflow_element": ("workflow", "executor"),
    "case_type_ui": ("case_type", "orchestrator"),
    "case_type_element": ("case_type", "executor"),
    ###########################
    "public_data_ui": ("public_data", "orchestrator"),
    "public_data_element": ("public_data", "executor"),
    ###########################
}


@dataclass(frozen=True)
class AgentBuildSpec:
    name: str
    agent_kind: settings.AgentKind
    model: str
    temperature: float
    base_url: str | None = None
    api_key: str | None = None


def _context_roots(kind: settings.AgentKind) -> tuple[Path, Path, Path]:
    scope, role = _PROMPT_REL[kind]
    sub = _CONTEXT_SUBDIR[kind]
    base = settings.CONTEXTS_DIR
    prompt_file = base / "prompts" / scope / f"{role}.txt"
    skills_root = base / "Skills" / sub
    memories_root = base / "memories" / sub
    return prompt_file, skills_root, memories_root


def _make_backend(skills_root: Path, memories_root: Path) -> CompositeBackend:
    """Build a concrete backend instance (deepagents>=0.7 rejects factories)."""
    skills_root.mkdir(parents=True, exist_ok=True)
    memories_root.mkdir(parents=True, exist_ok=True)
    _UPLOAD_SKILLS_ROOT.mkdir(parents=True, exist_ok=True)

    return CompositeBackend(
        default=StateBackend(),
        routes={
            _SKILLS_VPATH: FilesystemBackend(
                root_dir=str(skills_root),
                virtual_mode=True,
            ),
            "/skills/upload/": FilesystemBackend(
                root_dir=str(_UPLOAD_SKILLS_ROOT),
                virtual_mode=True,
            ),
            "/memories/": FilesystemBackend(
                root_dir=str(memories_root),
                virtual_mode=True,
            ),
        },
    )


_SHARED_TOOL_RECOVERY = (
    settings.CONTEXTS_DIR / "prompts" / "_shared" / "tool_recovery.txt"
)
_SHARED_RESOURCE_SCOPE = (
    settings.CONTEXTS_DIR / "prompts" / "_shared" / "resource_scope.txt"
)
_SHARED_UPLOADED_FILES = (
    settings.CONTEXTS_DIR / "prompts" / "_shared" / "uploaded_files.txt"
)
_SHARED_PLAN_MODE = settings.CONTEXTS_DIR / "prompts" / "_shared" / "plan_mode.txt"
_SHARED_ASK_MODE = settings.CONTEXTS_DIR / "prompts" / "_shared" / "ask_mode.txt"
_PLAN_ADDENDUMS_DIR = settings.CONTEXTS_DIR / "prompts" / "_shared" / "plan_addendums"
_UPLOAD_SKILLS_ROOT = settings.CONTEXTS_DIR / "Skills" / "Upload"

# Map AgentKind → plan addendum stem (MVP domains only).
_PLAN_ADDENDUM_BY_KIND: dict[settings.AgentKind, str] = {
    "api_ui": "api",
    "api_element": "api",
    "app_ui": "app",
    "app_element": "app",
    "component_create_ui": "component_create",
    "component_create_element": "component_create",
    "component_design_ui": "component_design",
    "component_design_element": "component_design",
}


def _plan_addendum_text(kind: settings.AgentKind) -> str:
    stem = _PLAN_ADDENDUM_BY_KIND.get(kind)
    if not stem:
        return ""
    path = _PLAN_ADDENDUMS_DIR / f"{stem}.txt"
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8-sig").strip()


def _load_system_prompt(
    prompt_file: Path,
    *,
    behavior_mode: str = "agent",
    agent_kind: settings.AgentKind | None = None,
) -> str:
    if not prompt_file.is_file():
        raise FileNotFoundError(f"Prompt file not found: {prompt_file}")
    text = prompt_file.read_text(encoding="utf-8-sig").strip()
    if not text:
        raise ValueError(f"Prompt file is empty: {prompt_file}")
    if _SHARED_TOOL_RECOVERY.is_file():
        shared = _SHARED_TOOL_RECOVERY.read_text(encoding="utf-8-sig").strip()
        if shared:
            text = f"{text}\n\n{shared}"
    if _SHARED_RESOURCE_SCOPE.is_file():
        scope_hint = _SHARED_RESOURCE_SCOPE.read_text(encoding="utf-8-sig").strip()
        if scope_hint:
            text = f"{text}\n\n{scope_hint}"
    if _SHARED_UPLOADED_FILES.is_file():
        upload_hint = _SHARED_UPLOADED_FILES.read_text(encoding="utf-8-sig").strip()
        if upload_hint:
            text = f"{text}\n\n{upload_hint}"
    mode = normalize_behavior_mode(behavior_mode)
    mode_file = (
        _SHARED_PLAN_MODE
        if mode == "plan"
        else _SHARED_ASK_MODE
        if mode == "ask"
        else None
    )
    if mode_file is not None and mode_file.is_file():
        mode_text = mode_file.read_text(encoding="utf-8-sig").strip()
        if mode_text:
            text = f"{text}\n\n{mode_text}"
    if mode == "plan" and agent_kind is not None:
        addendum = _plan_addendum_text(agent_kind)
        if addendum:
            text = f"{text}\n\n{addendum}"
    return text


def _is_mcp_connection_error(exc: BaseException) -> bool:
    if isinstance(exc, (httpx.ConnectError, httpcore.ConnectError, ConnectionError, OSError)):
        return True
    if isinstance(exc, BaseExceptionGroup):
        return any(_is_mcp_connection_error(sub) for sub in exc.exceptions)
    cause = exc.__cause__
    if cause is not None and cause is not exc:
        return _is_mcp_connection_error(cause)
    return False


def _mcp_connection_error_message(mcp_config: dict[str, Any]) -> str:
    servers = "\n".join(
        f"  - {name}: {cfg['url']}" for name, cfg in mcp_config.items()
    )
    return (
        "Cannot connect to MCP tool servers. "
        "One or more services are not running or not reachable.\n"
        f"Configured MCP endpoints:\n{servers}\n"
        "Start the required Tools services, for example:\n"
        "  cd src/backend/Microservices/AppBuilderTools && python main.py\n"
        "  cd src/backend/Microservices/WorkspaceTools && python main.py\n"
        "  cd src/backend/Microservices/KcsTools && python main.py\n"
        "  cd src/backend/Microservices/MicroserviceTools && python main.py\n"
        "  cd src/backend/Microservices/WorkDesignerTools && python main.py"
    )


async def _load_mcp_tools(
    client: MultiServerMCPClient,
    mcp_config: dict[str, Any],
) -> list[Any]:
    try:
        return await client.get_tools()
    except BaseException as exc:
        if _is_mcp_connection_error(exc):
            raise RuntimeError(_mcp_connection_error_message(mcp_config)) from exc
        raise


def local_scope_tools() -> list[Any]:
    """Local (non-MCP) tools for resource scope — always registered in every mode."""
    return [get_resource_scope, set_resource_scope]


async def build_agent(
    spec: AgentBuildSpec,
    checkpointer: Any,
    store: Any,
    *,
    subagents: list[CompiledSubAgent] | None = None,
    behavior_mode: str = "agent",
) -> Any:
    mode = normalize_behavior_mode(behavior_mode)
    # Subagent list is owned by orchestrators: Designers always; Executors only when
    # allows_mutations (agent). Do not wipe the list here.

    prompt_file, skills_root, memories_root = _context_roots(spec.agent_kind)
    mcp_config = settings.build_mcp_config(settings.mcp_servers_for(spec.agent_kind))

    client = MultiServerMCPClient(
        mcp_config,
        tool_interceptors=[ForwardRequestHeadersInterceptor()],
    )
    all_tools = await _load_mcp_tools(client, mcp_config)
    tools = filter_tools(all_tools, spec.agent_kind, behavior_mode=mode)
    # Local scope tools (not MCP): context switches needed in agent/plan/ask.
    tools = list(tools) + local_scope_tools()
    servers = ", ".join(mcp_config.keys())
    progress(
        f"MCP [{spec.name}/{mode}]: {servers} "
        f"({len(tools)}/{len(all_tools)} tools after policy+local scope)"
    )

    model = ChatOpenAI(
        model=spec.model,
        base_url=spec.base_url or settings.LLM_BASE_URL,
        api_key=spec.api_key or settings.LLM_API_KEY,
        temperature=spec.temperature,
        stream_usage=True,
    )
    system_prompt = _load_system_prompt(
        prompt_file,
        behavior_mode=mode,
        agent_kind=spec.agent_kind,
    )

    kwargs: dict[str, Any] = {
        "model": model,
        "tools": tools,
        "name": spec.name,
        "debug": settings.AGENT_DEBUG,
        "system_prompt": system_prompt,
        "memory": [_MEMORY_VPATH],
        "skills": [_SKILLS_VPATH],
        "store": store,
        "checkpointer": checkpointer,
        "backend": _make_backend(skills_root, memories_root),
        "cache": InMemoryCache(),
        "middleware": [surface_tool_errors],
    }
    if subagents:
        kwargs["subagents"] = subagents

    return create_deep_agent(**kwargs)
