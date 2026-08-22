---
name: catalog-components
description: >-
  Create and manage the component catalog inside an app. Covers KG sync,
  create_component, and handoff to component design.
---

# Catalog — Components

Load this skill when creating, listing, or deleting components in the app catalog.

## MCP server
**component-catalog-server** (mutations) + **knowledge-server** (graph)

## Knowledge graph (mandatory)

1. **`sync_app_graph()`** — at session start or after catalog changes
2. **`get_app_graph_summary()`** / **`find_app_components`** / **`find_app_pages`** — discover real GUIDs
3. Before **`delete_component`**: **`impact_delete_component_preview(guid)`**
4. After any catalog mutation: **`invalidate_app_graph_cache()`**

## Create component

```
create_component(
  englishName="UserCard",
  name="کارت کاربر",
  description="نمایش خلاصه پروفایل"
)
```

### `englishName` rules (validated server-side — invalid → error)
- Letters only `A-Z a-z` — **no** digits, spaces, underscores, or symbols
- **Must start with an uppercase letter** (PascalCase)
- Length 3–120
- Valid: `UserCard`, `NavBar` — Invalid: `userCard`, `nav_bar`, `card1`
- Convert non-conforming names first: `userCard` → `UserCard`. `name` (display label) has no such restriction.

**Capture the returned component `guid`** — required for design work.

For catalog components the create response guid **is** the component guid.
For pages/layouts, call `resolve_component` first (see below).

## Resolve component guid (`resolve_component`)

| `resourceType` | `resourceGuid` | When |
|----------------|----------------|------|
| `NORMAL` | component guid | standalone catalog component |
| `PAGE` | page guid | after `create_page` / before design |
| `LAYOUT` | layout guid | after `create_layout` / before design |

```
resolve_component(resourceType="PAGE", resourceGuid="<page-guid>")
# → use response data.guid for componentDesigner
```

## Typical end-to-end flow (new screen)

1. `sync_app_graph()` + clarify requirements
2. `create_component` → get **component guid** from response
3. `invalidate_app_graph_cache()`
4. Delegate to **`componentDesigner`** via `task` with:
   - component guid
   - clear design brief (layout, fields, actions)

Page-first flow:
1. `create_page` with `path` (see `catalog-pages-layouts`) → page guid
2. `resolve_component(resourceType="PAGE", resourceGuid="<page-guid>")` → backing guid
3. `invalidate_app_graph_cache()`
4. Delegate design to `componentDesigner` with the backing component guid

## List / inspect
- `list_components(searchText?)` — find by name
- `list_pages` / `list_layouts` — catalog context

## Delete
Only when user explicitly asks. Run `impact_delete_component_preview` first.

## Out of scope here
Element tree, states, properties, events inside a component → **componentDesigner** / **componentExecutor**.
