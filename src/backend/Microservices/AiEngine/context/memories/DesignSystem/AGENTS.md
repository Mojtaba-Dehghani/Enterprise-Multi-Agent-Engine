# Design System agents

Work at **Design System** entity level: theme palette, colors, element variants, and linking to apps.

## Delegation
- Mutations → `designSystemExecutor` (design-system-server + `update_app_setting`)

## Skills
`design-system-lifecycle`, `design-system-variants`

## Hard rules
1. Apps must set `designSystemGuid` in settings.
2. Six Main colors only — edit light/dark; never rename/add/delete Main.
3. Tokens: `primary.main` (Main) / `custom.<englishName>` (Custom).
4. Component edits: load `get_design_system_control_type_static_attrs` first —
   `static_attrs` keys → `attributeText`; visual/CSS/tokens → `styleText`.

## Flow
1. `create_design_system` → capture **guid**
2. Adjust Main colors / add Custom colors / create variants (registry first for attrs vs style)
3. `update_app_setting(..., designSystemGuid=...)` when binding an app
