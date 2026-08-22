---
name: update-style
description: Apply general, responsive, and hover styles to elements. Use after element creation.
---

# Update Style

## Tool
`update_element_style(guid, style, location)` — one location per call.

`location` is **required**: `general` | `xs` | `sm` | `md` | `lg` | `xl` | `hover`.

```text
update_element_style(guid, style={"color": "red"}, location="general")
update_element_style(guid, style={"fontSize": "14px"}, location="sm")
update_element_style(guid, style={"opacity": 0.8}, location="hover")
```

## Style Locations
| location | Purpose |
|----------|---------|
| `general` | Base styles (colors, spacing, typography) |
| `xs` / `sm` / `md` / `lg` / `xl` | Per-breakpoint overrides |
| `hover` | Hover-state styles |

## Rules
- Element must exist before applying style
- Grid breakpoint sizes (`xs`, `sm`, etc.) for `LAYOUT_CELL` go in **attrs** (`update_element_attrs`), not style
- Apply `general` before responsive breakpoints before `hover` when all are needed
- Never omit `location`
- **Design System color tokens** (prefer over raw hex when the app has a Design System):
  - Main: `primary.main`, `secondary.main`, `success.main`, `info.main`, `warning.main`, `error.main`
  - Custom: `custom.<englishName>` (e.g. `custom.primaryText`)
  - See `/skills/design-system-consume/SKILL.md` for list/get colors and assigning variants

## Verification
After update, optionally call `get_element_data` to confirm style was applied.
