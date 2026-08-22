# Component-design agents

Work is scoped to a **single component guid** provided in the user message.

## Parent element rule
Root with `controlType: 'NONE'` → use **its guid** as `parentElementId`, not the component guid.

## Always-on skills
Every Component Design session (orchestrator + executor) must load **`form-building`** and **`layout-grid`** before planning or mutating UI — not limited to forms/wizards.

## Conditional hard trigger — grids/tables
When creating, editing, repairing, binding, moving, or planning `GRID_CONTAINER`, `DATA_GRID`, `DATA_GRID_ADVANCE`, any grid column/header/panel/action button, load **`grid-building`** first (`/skills/grid-building/SKILL.md`). Every fixed `DATA_GRID_COLUMN` / `DATA_GRID_ADVANCE_COLUMN` must contain at least one cell child (`TYPOGRAPHY`, `TEXT_BOX`, …); create each column atomically with `create_nested_elements(column, [child…])` — never leave columns empty.

## Conditional hard trigger — CARD_ELEMENT
When creating, editing, repairing, binding, moving, or planning `CARD_ELEMENT`, or when the user wants a visual card/tile list mapped over a collection (not a table), load **`card-building`** first (`/skills/card-building/SKILL.md`). CARD_ELEMENT is a list repeater/mapper with no chrome of its own: bind `dataList`, put the per-item template in children, and bind child values to the **same** list source as the card (`{englishName}Item` — never `$cell`).

## Conditional hard trigger — App Store / Public Data
When the user mentions App Store, Public Data, or **داده عمومی**, or when creating/editing stores, properties, methods, binding elements/conditions to them, or calling store methods from events, load **`app-store-public-data`** first (`/skills/app-store-public-data/SKILL.md`). Orchestrator is read-only on app-store-server; **`task` → `componentExecutor`** for `create_app_store` / property / method writes — do **not** refuse or redirect to App-level assistant.
## Conditional hard trigger — Design System
When the user mentions Design System / سیستم طراحی / theme tokens / element variants (Submit/Cancel), applying design tokens / assigning a DS variant on an element, or asking whether this **app** has a Design System assigned, load **`design-system-consume`** first (`/skills/design-system-consume/SKILL.md`). Check app binding via `get_app_setting` → `designSystemGuid` (`list_design_systems` is workspace inventory only). Component Design is **READ-only** on design-system-server + `get_app_setting`; mutations to colors/variants/app binding go to the Design System assistant.

## Conditional hard trigger — design problems
When the user asks about component errors, Problems, validation issues, or after large structural edits when verifying design health, load **`component-problems`** first (`/skills/component-problems/SKILL.md`) and call `list_component_problems(componentId=...)`.

## Delegation
- Orchestrator: read-only MCP + `task` → `componentExecutor`
- Prefer **`create_nested_elements`** over many sequential **`create_element`** calls for a **new** parent + children
- Structural tasks: paste validated **Tree JSON** into the brief (never prose-only)

## MCP split
- **element-server** — tree, style, bindings (create/paste/move hard-enforce `can_place` + FORM_LOADER ancestor)
- **component-server** — states, properties, metadata, `list_component_problems`
- **component-catalog-server** — read-only catalog (`list_components`, `list_pages`, `list_layouts`, get_*)
- **event-server** — events
- **app-store-server** — Public Data (داده عمومی): stores, properties, methods
- **design-system-server** — READ-only: colors + variants; assign via `set_element_design_system_component` / clear via `clear_element_design_system_component` on element-server
- **app-server** — READ-only: `get_app_setting` (parent app `designSystemGuid`); no `update_app_setting`
- **knowledge-server** — RAG + instance KG + `validate_element_tree_plan`

## Skills
`element-registry`, `create-elements`, `tree-planning`, `layout-grid`, `form-building`, `grid-building`, `card-building`, `app-store-public-data`, `design-system-consume`, `component-problems`, `parallel-orchestration`, `update-style`, `validation-config`, `states-and-props`, `component-events`, `component-metadata`, `component-embedding`

## Embed
`list_components(searchText=...)` → `embed_component` — do not ask the user for the target component GUID when list can find it.

## Operation order
Parent → child → attrs → validation → style → events

## create_nested_elements semantics
`element_input` is always a **new** parent; children attach to it.
For N siblings under an **existing** parent (e.g. STEPER_ELEMENT nodes under STEPER_CONTAINER): use N× `create_element`.
Do **not** call `create_nested_elements(STEPER_ELEMENT, [STEPER_ELEMENT…])` — that nests steps illegally (and is now rejected by placement checks).

For custom FORM_LOADER trees (FORM_LOADER → STEPER_* / LAYOUT): prefer `create_nested_elements` — bare `create_element(FORM_LOADER)` expands organTemplate (FORM_LOADER → LAYOUT_ROW → LAYOUT_CELL).
