---
name: component-problems
description: Design-time validation via list_component_problems — errors, warnings, and fix loops for the current component.
---

# Component problems (Problems tab)

Design-time validation for the **current** component — same source as the app-designer Problems debugger.

## When to load
- User asks about errors, warnings, Problems, validation issues, or why a component is broken
- Before large fix passes and after structural edits (bindings, events, tree moves)

## Tool
```
list_component_problems(componentId="<current component guid>")
```

Read-only on **component-server**. No language parameter.

## Response
- `problems`: list of `{ message, type, source, metadata }`
  - `type`: `ERROR` | `WARNING` | `INFO` — fix `ERROR` first
  - `source`: e.g. `ELEMENT`, `GENERAL_EVENT`, `COMPONENT_JS_FUNCTION`, `COMPONENT_REMOTE_API`
  - `metadata.nodeId` (ELEMENT): target element guid for updates

## Fix loop
1. `list_component_problems(componentId=...)`
2. Plan fixes by source (element attrs/style/bindings → element-server; events → event-server; states/props/JS/API → component-server)
3. Apply via write tools / `task` → `componentExecutor`
4. Re-run `list_component_problems` to verify

## Rules
- Only call with the **session** `componentId`
- Do not invent or call upstream GraphQL names as tools
