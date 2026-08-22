from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from api.prompts import component_prompt, frame_user_prompt  # noqa: E402
from api.schemas import ComponentQueryRequest  # noqa: E402
from core.behavior_mode import (  # noqa: E402
    agent_cache_key,
    allows_mutations,
    allows_subagents,
    normalize_behavior_mode,
)
from services.plan_artifact import extract_plan_artifact  # noqa: E402

def test_normalize_behavior_mode_defaults() -> None:
    assert normalize_behavior_mode(None) == "agent"
    assert normalize_behavior_mode("") == "agent"
    assert normalize_behavior_mode("PLAN") == "plan"
    assert normalize_behavior_mode("ask") == "ask"
    assert normalize_behavior_mode("nope") == "agent"


def test_allows_mutations_only_in_agent() -> None:
    """Executor subagents and mutation MCP tools: agent only."""
    assert allows_mutations("agent") is True
    assert allows_mutations("plan") is False
    assert allows_mutations("ask") is False
    # allows_subagents is an alias kept for older call sites.
    assert allows_subagents("agent") is True
    assert allows_subagents("plan") is False
    assert allows_subagents("ask") is False


def test_agent_cache_key_includes_mode() -> None:
    base = "http://x\0key\0model"
    assert agent_cache_key(base, "plan") == f"{base}\0plan"
    assert agent_cache_key(base, "agent") != agent_cache_key(base, "plan")


def test_frame_user_prompt_plan_not_execute() -> None:
    text = frame_user_prompt(
        "وصل کن به سرویس",
        behavior_mode="plan",
        context_line="محدوده: x",
    )
    assert "اجرا کن" not in text
    assert "Plan" in text
    assert "وصل کن به سرویس" in text
    assert "plan+json" in text
    assert "سوال" in text
    assert "هدف فقط تولید یک طرح اجرایی (plan) است." not in text
    assert "فقط وقتی طرح قابل اجرا شد، در پایان `plan+json` بده." in text


def test_frame_user_prompt_plan_clarify_before_fence() -> None:
    text = frame_user_prompt("وصل کن", behavior_mode="plan")
    assert "نیازمندی‌های مسدودکننده" in text
    assert "`plan+json` نده" in text
    assert "فقط وقتی طرح قابل اجرا شد، در پایان `plan+json` بده." in text
    assert "هدف فقط تولید یک طرح اجرایی (plan) است." not in text


def test_component_prompt_modes() -> None:
    agent_body = ComponentQueryRequest(
        prompt="وصل کن",
        component_id="abc",
        behavior_mode="agent",
    )
    plan_body = ComponentQueryRequest(
        prompt="وصل کن",
        component_id="abc",
        behavior_mode="plan",
    )
    agent_text = component_prompt(agent_body)
    plan_text = component_prompt(plan_body)
    assert "اجرا کن" in agent_text
    assert "اجرا کن" not in plan_text
    assert "Plan" in plan_text


def test_extract_plan_artifact() -> None:
    text = (
        "## plan\n\n```plan+json\n"
        '{"title": "Ticketing", "markdown": "step 1", '
        '"todos": [{"id": "1", "content": "create app", "status": "pending"}], '
        '"risks": ["api missing"]}\n```'
    )
    art = extract_plan_artifact(text)
    assert art is not None
    assert art["title"] == "Ticketing"
    assert art["todos"][0]["content"] == "create app"
    assert art["risks"] == ["api missing"]
    assert art["version"] == 1
    assert art["phases"] == []


def test_extract_plan_artifact_v2_flattens_phases() -> None:
    text = """```plan+json
{
  "version": 2,
  "title": "Users",
  "markdown": "## Goal\\nlist users",
  "goal": "list users",
  "assumptions": ["app exists"],
  "phases": [
    {
      "id": "p1",
      "name": "API",
      "domain": "api",
      "todos": [
        {
          "id": "t1",
          "content": "create GET /users",
          "depends_on": [],
          "acceptance": "operation exists"
        }
      ]
    }
  ],
  "bindings": [
    {"element": "Table", "service": "GET /users", "field": "items", "notes": ""}
  ],
  "todos": [],
  "risks": [],
  "open_questions": ["page size?"]
}
```"""
    art = extract_plan_artifact(text)
    assert art is not None
    assert art["version"] == 2
    assert art["goal"] == "list users"
    assert art["assumptions"] == ["app exists"]
    assert len(art["phases"]) == 1
    assert art["phases"][0]["todos"][0]["acceptance"] == "operation exists"
    assert art["todos"][0]["id"] == "t1"
    assert art["bindings"][0]["element"] == "Table"
    assert art["open_questions"] == ["page size?"]


def test_extract_plan_artifact_no_markdown_fallback_to_raw() -> None:
    text = """```plan+json
{"version": 2, "title": "T", "goal": "G", "phases": [], "todos": [], "open_questions": []}
```"""
    art = extract_plan_artifact(text)
    assert art is not None
    assert art["markdown"] == ""
    assert art["title"] == "T"


def test_strip_plan_fence() -> None:
    from services.plan_artifact import strip_plan_fence

    text = "hello\n\n```plan+json\n{\"title\": \"x\"}\n```\n\nbye"
    assert strip_plan_fence(text) == "hello\n\nbye"


def test_extract_plan_artifact_missing() -> None:
    assert extract_plan_artifact("just text") is None


if __name__ == "__main__":
    test_normalize_behavior_mode_defaults()
    test_allows_mutations_only_in_agent()
    test_agent_cache_key_includes_mode()
    test_frame_user_prompt_plan_not_execute()
    test_frame_user_prompt_plan_clarify_before_fence()
    test_component_prompt_modes()
    test_extract_plan_artifact()
    test_extract_plan_artifact_v2_flattens_phases()
    test_extract_plan_artifact_no_markdown_fallback_to_raw()
    test_strip_plan_fence()
    test_extract_plan_artifact_missing()
    print("all behavior_mode tests passed")
