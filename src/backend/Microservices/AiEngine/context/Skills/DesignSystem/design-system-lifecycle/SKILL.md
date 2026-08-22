---
name: design-system-lifecycle
description: >-
  Create and manage Design Systems: Main/Custom colors, and link apps via designSystemGuid.
---

# Design System Lifecycle

Load before `create_design_system`, color CRUD, or `update_app_setting(..., designSystemGuid=...)`.

## MCP server

**design-system-server** (+ **app-server** for app link)

## Create Design System

```
create_design_system(name="تم اصلی", englishName="MainTheme")
```

Capture the returned **guid**. Backend seeds six Main colors and default Custom colors.

## App link (required for runtime theme)

```
get_app_setting(guid="<app-guid>")
# if designSystemGuid empty:
update_app_setting(guid="<app-guid>", designSystemGuid="<design-system-guid>")
```

Without this binding, colors/variants do not apply at app runtime.

## Main colors (HARD)

Exactly: `primary`, `secondary`, `success`, `info`, `warning`, `error`.

- Allowed: update `lightColor` / `darkColor` only
- Forbidden: rename, create another Main, delete Main

```
update_design_system_color(
  guid="<color-guid>",
  lightColor="#1976d2",
  darkColor="#90caf9",
)
```

Resolve color guids with `list_design_system_colors(designSystemGuid)`.

## Custom colors

Any non-Main color (including seeded Custom like `primaryText`):

- `create_design_system_color` — Custom only (server rejects Main english names)
- `update_design_system_color` / `delete_design_system_color` allowed

## Style token format (for variants / element styles)

| Kind | Token |
|------|--------|
| Main | `primary.main`, `secondary.main`, `success.main`, `info.main`, `warning.main`, `error.main` |
| Custom | `custom.<englishName>` e.g. `custom.primaryText`, `custom.ali` |

## Read

- `list_design_systems` / `get_design_system`
- `list_design_system_colors` / `get_design_system_color`
