---
name: custom-code
description: Edit custom-code component source and keep properties in sync with component-server.
---

# Custom-Code Components

No visual element tree — UI is implemented in source code.

## MCP servers
- **component-code-server** — `get_component_code`, `update_component_code`
- **component-server** — properties, metadata, Javascript functions (`create_javascript_function`, `update_javascript_function_code`, `*_javascript_function_parameter`)

For run-query workflow see `/skills/component-run-query/SKILL.md`.

## Workflow
1. `get_component_code` — read before any edit
2. Apply changes with `update_component_code` — send **full** source in `eventText` (no partial patches)
3. Property changes → component-server **and** update code so metadata and source stay aligned

## Rules
- Scoped to one `component_id` from the user message
- Out of scope: element tree, pages, layouts, app catalog
