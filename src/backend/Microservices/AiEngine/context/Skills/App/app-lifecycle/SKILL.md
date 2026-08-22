---
name: app-lifecycle
description: >-
  Create and manage the App entity: metadata, settings, and default pages/layouts.
---

# App Lifecycle

Load before `create_app`, `update_app`, `update_app_setting`, or `update_app_default_page`.

## MCP server

**app-server**

## Create app

```
create_app(
  name="فروشگاه",
  englishName="Shop",
  description="اپ فروش آنلاین",
)
```

### `englishName` rules (validated server-side — invalid → error)

- Letters only `A-Z a-z` — **no** digits, spaces, underscores, or symbols
- **Must start with an uppercase letter** (PascalCase)
- Length 3–120
- Valid: `Shop`, `Crm`, `ProductCatalog` — Invalid: `shop`, `crm`, `shop1`, `my_app`
- If the user's name doesn't conform, convert it first: `shop` → `Shop`, `my app` → `MyApp`. `name` (display label) has no such restriction. |

**Capture the returned app `guid`.**

## Update metadata

```
update_app(
  guid="<app-guid>",
  name="نام جدید",
  description="..."
)
```

## Settings

```
update_app_setting(
  guid="<app-guid>",
  metaTitle="...",
  primaryColor="#1976d2",
  defaultLanguage="fa",
  designSystemGuid="<design-system-guid>",
)
```

**Design System (required for theme at runtime):** every app should set `designSystemGuid`. Resolve via Design System assistant / `list_design_systems`, then pass it here. Without it, Main/Custom colors and variants do not apply.

## Default pages & layouts

Resolve page/layout GUIDs via **componentCreateDesigner** (catalog) first, then:

```
update_app_default_page(
  guid="<app-guid>",
  userPageId="<page-guid>",
  userLayoutId="<layout-guid>",
  guestPageId="<guest-page-guid>",
  guestLayoutId="<guest-layout-guid>"
)
```

## Read

- `list_apps` — discover apps
- `get_app(guid)` — full metadata
- `get_app_setting(guid)` — presentation/runtime settings
