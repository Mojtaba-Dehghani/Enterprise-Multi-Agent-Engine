---
name: design-system-variants
description: >-
  Create and edit Design System element variants (Submit/Cancel/…) with styleText
  tokens and registry static_attrs for attributeText.
---

# Design System Variants

Load when creating or editing Design System **components** (element variants per `controlType`).

## MCP

**design-system-server**

- Read: `list_design_system_components`, `get_design_system_component`,
  `get_design_system_control_type_static_attrs`
- Write: `create_design_system_component`, `update_design_system_component` (name only),
  `update_design_system_component_style`, `update_design_system_component_attrs`,
  `delete_design_system_component`, `set_default_design_system_component`

## Concept

A Design System Component is a named variant for a UI control type (e.g. BUTTON → Submit / Cancel)
storing `styleText` and `attributeText` applied when assigned on a canvas element.

Only a subset of element types support variants (`DesignSystemControlType` / ui-builder
`elementJson`): e.g. `BUTTON`, `TEXT_BOX`, `CHECK_BOX`, … — not layout/grid/organ types.

## Route: attrs vs style (HARD)

Before changing a Design System component, decide **where** the change belongs:

1. Resolve `controlType` (`get_design_system_component` / list / create intent).
2. **Always** call `get_design_system_control_type_static_attrs(controlType)`.
3. Classify the requested change:
   - Property name is in returned `static_attrs` → **`attributeText`** via
     `update_design_system_component_attrs` (or `attributeText` on create).
   - Visual/CSS/theme look (colors, padding, tokens like `primary.main`) → **`styleText`**
     via `update_design_system_component_style` (or `styleText` on create).
4. Never invent keys. Never simulate a `static_attrs` prop by tweaking `styleText`.
   If the user asks for a prop that is not in `static_attrs` and is not a style, say so.

```
get_design_system_control_type_static_attrs(controlType="<CONTROL>")
# then attrs tool and/or style tool based on step 3
```

## Create

```
get_design_system_control_type_static_attrs(controlType="BUTTON")
create_design_system_component(
  designSystemGuid="<ds-guid>",
  name="انصراف",
  englishName="Cancel",
  controlType="BUTTON",
  styleText={"backgroundColor":"error.main","color":"custom.primaryText"},
  attributeText={...keys from static_attrs only...},
  isDefault=false,
)
```

`styleText` / `attributeText` are always **objects** on the tool; the server stringifies them for upstream.

Use design tokens — not raw hex — for theme colors:

- Main: `primary.main`, `error.main`, …
- Custom: `custom.<englishName>`

## Update (separate tools)

```
get_design_system_component(guid="<variant-guid>")
get_design_system_control_type_static_attrs(controlType="<from record>")

# static_attrs change:
update_design_system_component_attrs(guid="<variant-guid>", attributeText={...})

# style/CSS/token change:
update_design_system_component_style(guid="<variant-guid>", styleText={...})
```

Metadata only:

```
update_design_system_component(guid="<variant-guid>", name="...")
```

## Default variant

```
set_default_design_system_component(guid="<variant-guid>", isDefault=true)
```

## Assign on canvas

Assigning a variant onto an element is **not** done here — Component Design uses
`set_element_design_system_component` / `clear_element_design_system_component` on element-server.

## Read

`list_design_system_components(designSystemGuid, controlType?)` → pick guid for updates
or for Component Design assign briefs.
