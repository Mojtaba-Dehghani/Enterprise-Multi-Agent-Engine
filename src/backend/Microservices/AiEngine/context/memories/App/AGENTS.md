# App agents

Work at **App entity** level: create/edit the application itself, then delegate in-app work.

## Delegation
- App mutations → `appExecutor` (app-server)
- Pages, layouts, components, UI → `componentCreateDesigner`

## Skills
`app-lifecycle`, `app-delegation`

## Flow
1. `create_app` → capture **app guid**
2. Delegate to `componentCreateDesigner` with app guid for catalog + design
3. `update_app_default_page` after pages/layouts exist
