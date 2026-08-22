# Behavior modes (Agent / Plan / Ask)

Wire field: `behavior_mode` on every `*QueryRequest` (`agent` | `plan` | `ask`, default `agent`).

## Modes

| Mode | Designer subagents | Executor subagents | Mutations | Role |
|------|--------------------|--------------------|-----------|------|
| `agent` | yes (hierarchy always registered) | yes (`allows_mutations`) | yes | Execute |
| `plan` | yes (same tree as agent; use for scoped research / plan) | no | no | Specialist planner: research → clarify if needed → fine-grained plan + `plan+json` when Build-ready |
| `ask` | yes (same designer tree) | no | no | Concise Q&A only (no structured plan unless user asks — then redirect to Plan mode) |

Orchestrators register Designer subagents unconditionally and wrap Executor create/append in `if allows_mutations(mode)`. Factory does not strip the subagent list; mutation tools stay gated by `filter_tools` / `allows_mutations`.

Shared prompts: `context/prompts/_shared/plan_mode.txt`, `ask_mode.txt`.

User-message framing (`api/prompts.py`): Plan/Ask never use «اجرا کن»; they label the user text as a requirement/question. Plan mode asks clarifying questions (no `plan+json`) when blocking requirements are missing; only when the plan is executable does framing require `plan+json`.

### Clarify-before-plan

If research leaves blocking open questions (e.g. which API/service to wire, create vs reuse), the model must **not** emit `plan+json` — only a short status + critical questions. A Build-ready plan has at least one executable todo and empty `open_questions`.

Domain plan addendums (MVP): `context/prompts/_shared/plan_addendums/{api,app,component_create,component_design}.txt` — appended in Plan mode for matching `AgentKind` via factory.

## Dual trees

Implement in lockstep:

- Backend: `gen3/ai/.../AiEngine` and `AI_Engine/.../AiEngine`
- Frontend: `gen3/ai/.../AiChat` and `page_builder/packages/ai-chat`

## Frontend flow

1. User selects Plan → send prompt with `behavior_mode=plan` (same `thread_id`).
2. If the reply is clarify-only (no executable plan), UI shows prose/questions — **no Build**.
3. When a Build-ready plan arrives, UI shows plan card (phases collapsed by default, bindings) / Build. Build is shown only when `open_questions` is empty **and** there is at least one todo (top-level or under phases).
4. Build switches to Agent, same thread, prompt «طبق آخرین پلن… اجرا کن» — **full plan only** (no phase-scoped Build).

## SSE `type: "plan"`

Supports schema **v1** and **v2**. Prefer v2 from the model; parser flattens `phases[].todos` into top-level `todos` when needed.

```json
{
  "version": 2,
  "title": "...",
  "markdown": "...",
  "goal": "...",
  "assumptions": [],
  "phases": [
    {
      "id": "p1",
      "name": "...",
      "domain": "api",
      "todos": [
        { "id": "t1", "content": "...", "depends_on": [], "acceptance": "..." }
      ]
    }
  ],
  "bindings": [
    { "element": "...", "service": "...", "field": "...", "notes": "..." }
  ],
  "todos": [],
  "risks": [],
  "open_questions": []
}
```

Also: `mode_suggestion` — e.g. switch to agent after plan.

## Parity checklist

- [ ] `plan_mode.txt` / `ask_mode.txt` identical in both AiEngine trees
- [ ] `plan_addendums/*` + factory hook in both trees
- [ ] `plan_artifact.py` + behavior tests in both trees
- [ ] Plan card types/UI in gen3 AiChat and page_builder ai-chat
- [ ] This doc updated in both trees (`Microservices/AiEngine/docs` and `AI_Engine/docs`)
