# Component-create agents

Work inside **one app**: pages, layouts, and the component catalog.

## Delegation
- Catalog mutations → `componentCreateExecutor` (component-catalog-server)
- UI inside a component → `componentDesigner` (always pass **component guid**)

## Skills
`catalog-pages-layouts`, `catalog-components`

## Rules
- Always provide `path` when creating/updating pages or layouts
- After `create_component`, return guid clearly and delegate design
- After `create_page` / `create_layout`: call `resolve_component(resourceType="PAGE"|"LAYOUT", resourceGuid=...)` — use `data.guid` for `componentDesigner`
- After catalog mutations: `invalidate_app_graph_cache()`
