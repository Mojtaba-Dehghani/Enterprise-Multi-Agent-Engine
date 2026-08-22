---
name: app-delegation
description: When to delegate from AppDesigner to componentCreateDesigner and what to pass.
---

# App Delegation

AppDesigner owns the **App entity**. Everything **inside** an app goes to **componentCreateDesigner**.

## Delegation map

| Task | Handler |
|------|---------|
| Create / update / delete App entity | `appExecutor` |
| App settings, default page/layout | `appExecutor` |
| Pages, layouts, component catalog | `componentCreateDesigner` |
| UI inside a component | `componentCreateDesigner` → `componentDesigner` |

## Brand-new app flow

1. `appExecutor`: `create_app` → **app guid**
2. `componentCreateDesigner`: brief with app guid — build pages, layouts, components
3. `appExecutor`: `update_app_default_page` once landing page/layout exist

## Edit existing app

1. `list_apps` / `get_app` → resolve **app guid**
2. Metadata/settings → `appExecutor`
3. In-app work → `componentCreateDesigner` with the app guid

## Brief format for componentCreateDesigner

Always include:
- **app guid** (from create or lookup) — use a clear label such as `app guid: <guid>`
- What to build (page names, routes, components)
- Language preference if relevant

Example task brief:
```
در اپ با app guid: <app-guid>
- یک صفحه dashboard با مسیر /dashboard بساز
- یک کامپوننت userCard بساز و داخلش UI طراحی کن
```

## Do not
- Call component-catalog or element tools from AppDesigner — read-only app-server only
- Skip app guid when delegating downward
