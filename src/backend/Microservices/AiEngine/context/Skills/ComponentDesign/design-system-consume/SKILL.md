---
name: design-system-consume
description: >-
  Read Design System colors/variants and assign variants on elements. Do not mutate DS.
---

# Design System (consume from Component Design)

Load when the user mentions Design System / سیستم طراحی / theme tokens / element variants (Submit/Cancel), when applying colors via design tokens, or when asking whether this **app** has / is bound to a Design System.

## Access (HARD)

Component Design has **READ-only** tools on **design-system-server**:

- `list_design_systems`, `get_design_system`
- `list_design_system_colors`, `get_design_system_color`
- `list_design_system_components`, `get_design_system_component`

Plus **app-server** read: `get_app_setting` (to check `designSystemGuid` on the parent app).

**Forbidden here:** create/update/delete Design System, colors, or variants; `update_app_setting` / binding a DS to an app. Tell the user to use the Design System assistant.

## Does this app have a Design System? (HARD)

`list_design_systems` lists Design Systems in the **workspace** — it does **not** mean the current app is bound to one.

Correct check:

1. `resolve_component(resourceType="NORMAL", resourceGuid=<component-guid>)` → read `appId`
2. `get_app_setting(guid=<appId>)` → read `designSystemGuid`
3. If empty / missing → app has **no** Design System assigned
4. If set → optionally `get_design_system(guid=<designSystemGuid>)` for name; compare to a known DS guid if the user asked “is **this** DS assigned?”

Never answer “yes, the app has a DS” from `list_design_systems` alone.

## Assign / clear variant on element

**Orchestrator (HARD):** you do **not** have write tools. Never print fake tool XML (`<invoke>`, `<tool_call>`, etc.) in the chat. Resolve IDs with read tools, then **`task` → `componentExecutor`**.

**Executor** calls the real MCP tools only:

```
set_element_design_system_component(
  element_guid="<element-UUID>",
  designSystemComponentGuid="<variant-UUID>",
)

clear_element_design_system_component(element_guid="<element-UUID>")
```

### Args (HARD)

| Arg | Must be | Must NOT be |
|-----|---------|-------------|
| `element_guid` | Element **UUID** (`guid` from `find_component_elements`) | `englishName` like `ControlButton_…`, or invented `elementId` / `componentId` |
| `designSystemComponentGuid` | Variant **UUID** from `list_design_system_components` | Name / englishName of the variant |

### Workflow

1. If the user gives an englishName (`ControlButton_…`): `find_component_elements(component_id, search_text=...)` → take `guid`.
2. Resolve variant: `list_design_system_components(designSystemGuid, controlType=...)` → take variant `guid`.
3. Orchestrator: `task` → `componentExecutor` with the exact two-arg call above.
4. Executor: call `set_element_design_system_component` / `clear_…` via MCP (not text).

When a variant is assigned, prefer editing the Design System variant (via DS assistant) over local `update_element_style`.

## Style tokens (update_element_style)

| Kind | Value |
|------|--------|
| Main | `primary.main`, `secondary.main`, `success.main`, `info.main`, `warning.main`, `error.main` |
| Custom | `custom.<englishName>` |

```
update_element_style(guid, style={"color": "primary.main"}, location="general")
```

## App binding (assign DS to app)

Binding is `update_app_setting(guid=<appId>, designSystemGuid=<ds-guid>)` — **Design System / App assistants only**, not Component Design.

If the user asks to assign and `get_app_setting` shows empty `designSystemGuid`, say so and redirect to the Design System assistant with `appId` + DS guid.
