---
name: component-metadata
description: Read and update current component metadata via component-server (resolve_component, update_component).
---

# Component Metadata (component-server)

## Read — `resolve_component`

```
resolve_component(resourceType="NORMAL", resourceGuid="<current component guid>")
```

| Need | Call |
|------|------|
| Page → backing component | `resolve_component(resourceType="PAGE", resourceGuid="<page-guid>")` → `data.guid` |
| Layout → backing component | `resolve_component(resourceType="LAYOUT", resourceGuid="<layout-guid>")` → `data.guid` |
| Current component metadata | `resolve_component(resourceType="NORMAL", resourceGuid="<component-guid>")` |

For the element tree: `sync_component_graph` + `get_component_tree_overview` / `find_component_elements`.

## Run queries
See `/skills/component-run-query/SKILL.md` — attach API services or Javascript functions to the component.

## Update — `update_component`
Partial update for name / englishName / description only.

## Rules
- Only the **current** component from session scope (unless resolving PAGE/LAYOUT → backing guid)
- Element tree changes use **element-server**, not `update_component`
