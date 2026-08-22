---
name: form-building
description: >-
  Always-on Component Design skill. FORM_LOADER, FORM fields, and UI tree contracts
  for every component session — not limited to login/wizard requests.
---

# Form Building

Core **Component Design** skill for UI trees that collect input or use FORM_LOADER / field patterns.

Covers login, registration, settings, multi-step wizards, dashboards with filters, and any screen with FORM-category controls — build **once**, with **no duplicate fields**.

**Always-on for Component Design:** orchestrator and executor must `read_file` this skill **and** `/skills/layout-grid/SKILL.md` at the start of every Component Design session — not only when the user says «فرم». Do not rely on memory.

---

## Before you create anything

1. `sync_component_graph(component_id)`
2. `get_component_tree_overview(component_id)` or `find_component_elements(component_id, search_text="username")`
3. If matching fields already exist (same label, `englishName`, or role):
   - **Do not** create them again
   - Use `update_element_attrs` / `update_element_style` / `update_element_validation`, or skip if already correct
4. Plan the **full form** in one Tree JSON, then `validate_element_tree_plan(tree, check_attributes=true)` until `valid: true`

**Mandatory:** every form design **must** include a `FORM_LOADER` root. All `category: FORM` fields (`TEXT_BOX`, `CHECK_BOX`, `DATE_PANEL`, …) go **inside** that `FORM_LOADER` subtree — never place them directly under the component root.

Typical structure: `FORM_LOADER` → `LAYOUT` → `LAYOUT_ROW` → `LAYOUT_CELL` → fields (+ `BUTTON` for submit).

Multi-step: `FORM_LOADER` → `STEPER_CONTAINER` → `STEPER_ELEMENT`(s) → each step: `LAYOUT` → `LAYOUT_ROW` → `LAYOUT_CELL` → fields.

---

## Registry element types for forms

| Role | elementType | Notes |
|------|-------------|--------|
| Form wrapper | `FORM_LOADER` | Required root for react-hook-form forms; `childrenElementTypes: ALL` |
| Multi-step shell | `STEPER_CONTAINER` → `STEPER_ELEMENT` | Only `STEPER_ELEMENT` under container; siblings, never nested |
| Vertical layout | `LAYOUT` → `LAYOUT_ROW` → `LAYOUT_CELL` | Standard grid; one row per field or group fields in one cell |
| Text / username | `TEXT_BOX` | `attrs.type: "text"`, `attrs.label`, `attrs.variant: "outlined"` |
| Password | `TEXT_BOX` | Same type; `attrs.type: "password"` |
| Remember me | `CHECK_BOX` | `attrs.label` |
| Submit | `BUTTON` | `dynamic_attrs.children` for button text (e.g. «ورود») |

Always confirm attrs with `get_elementType_data(elementType, "full")` before planning.

**Password is not a separate element type** — use `TEXT_BOX` with `type: "password"`.

---

## FORM_LOADER state vs component state

`FORM_LOADER` is not just a visual wrapper. Behind the scenes it owns a **react-hook-form** form state. FORM elements inside that subtree store their **current live value** in the FORM_LOADER state.

This means:

- If an event operation needs the **current value right now** from a form field, prefer reading it from the form via `set_event_operation_input_from_form(...)`.
- Do **not** create a component state for every form field by default. In many form flows, FORM_LOADER state is already enough.
- Create component state **only when the value must live outside the form state**, such as:
  - sharing the value with non-form elements or non-form events
  - storing a mirrored value for broader component logic outside the form
  - cases where another binding explicitly needs component state (API input from state, cross-component logic, …)
- For conditions that compare a form field value, see `/skills/advanced-condition/SKILL.md` § Operand sources.

## Binding form fields to state (only when needed)

When a FORM field's **منبع داده** (`dataSource`) is bound to **component state**:

1. `connect_element_data_source_to_state` — sets **initial** field value from state (`defaultValue` semantics, not controlled `value`)
2. `FORM_LOADER` still keeps the field's **live edited value** internally via react-hook-form
3. Add **`OnChange`** on the same element + **`create_event_operation_set_state`**
4. Wire that operation input with `set_event_operation_input_from_form(...)` so the new value is read from the current form state and written back to component state

Without step 3-4, the UI shows what the user types but component state never updates — so conditions, API inputs, and other bindings that read component state will be wrong.

For writing **into** a form field from outside, use `create_event_operation_set_form_field(...)` on the target field inside the `FORM_LOADER`.

Load `/skills/element-registry/SKILL.md` § dataSource and `/skills/component-events/SKILL.md` § FORM_LOADER / dataSource rules.

---

## Login form — canonical Tree JSON

Use this structure as the **single source of truth**. Adjust labels to the user's language.

```json
{
  "elementType": "FORM_LOADER",
  "attrs": { "errorMode": "onSubmit" },
  "children": [
    {
      "elementType": "LAYOUT",
      "attrs": {
        "container": true,
        "spacing": 2,
        "rowSpacing": 2,
        "xs": 12, "sm": 12, "md": 12, "lg": 12
      },
      "children": [
        {
          "elementType": "LAYOUT_ROW",
          "attrs": {
            "container": true,
            "item": true,
            "spacing": 2,
            "rowSpacing": 2,
            "xs": 12, "sm": 12, "md": 12, "lg": 12
          },
          "children": [
            {
              "elementType": "LAYOUT_CELL",
              "attrs": { "item": true, "xs": 12, "sm": 12, "md": 12, "lg": 12 },
              "children": [
                {
                  "elementType": "TEXT_BOX",
                  "attrs": {
                    "label": "نام کاربری",
                    "placeholder": "نام کاربری را وارد کنید",
                    "variant": "outlined",
                    "size": "small",
                    "type": "text"
                  },
                  "englishName": "usernameInput"
                }
              ]
            }
          ]
        },
        {
          "elementType": "LAYOUT_ROW",
          "attrs": {
            "container": true,
            "item": true,
            "spacing": 2,
            "rowSpacing": 2,
            "xs": 12, "sm": 12, "md": 12, "lg": 12
          },
          "children": [
            {
              "elementType": "LAYOUT_CELL",
              "attrs": { "item": true, "xs": 12, "sm": 12, "md": 12, "lg": 12 },
              "children": [
                {
                  "elementType": "TEXT_BOX",
                  "attrs": {
                    "label": "رمز عبور",
                    "placeholder": "رمز عبور را وارد کنید",
                    "variant": "outlined",
                    "size": "small",
                    "type": "password"
                  },
                  "englishName": "passwordInput"
                }
              ]
            }
          ]
        },
        {
          "elementType": "LAYOUT_ROW",
          "attrs": {
            "container": true,
            "item": true,
            "spacing": 2,
            "rowSpacing": 2,
            "xs": 12, "sm": 12, "md": 12, "lg": 12
          },
          "children": [
            {
              "elementType": "LAYOUT_CELL",
              "attrs": { "item": true, "xs": 12, "sm": 12, "md": 12, "lg": 12 },
              "children": [
                {
                  "elementType": "CHECK_BOX",
                  "attrs": { "label": "مرا به خاطر بسپار" },
                  "englishName": "rememberMeCheckbox"
                }
              ]
            }
          ]
        },
        {
          "elementType": "LAYOUT_ROW",
          "attrs": {
            "container": true,
            "item": true,
            "spacing": 2,
            "rowSpacing": 2,
            "xs": 12, "sm": 12, "md": 12, "lg": 12
          },
          "children": [
            {
              "elementType": "LAYOUT_CELL",
              "attrs": { "item": true, "xs": 12, "sm": 12, "md": 12, "lg": 12 },
              "children": [
                {
                  "elementType": "BUTTON",
                  "attrs": { "variant": "contained" },
                  "dynamic_attrs": { "children": "ورود" },
                  "englishName": "loginButton"
                }
              ]
            }
          ]
        }
      ]
    }
  ]
}
```

Run `validate_element_tree_plan(tree, check_attributes=true)` until `valid: true`.

---

## Execution: one task, one Tree JSON

For a login-sized form (≤ 10 leaf controls) **or** a multi-step wizard:

1. **One** `task` → `componentExecutor` only (prefer one task for the whole wizard)
2. Brief **must** contain `Tree JSON:` + the validated object (never prose-only field lists)
3. Executor uses **`create_nested_elements`** for FORM_LOADER + LAYOUT children — **not** bare `create_element(FORM_LOADER)` (organTemplate injects LAYOUT_ROW → LAYOUT_CELL without `LAYOUT`)
4. If bare FORM_LOADER was already created (`organ: true`): create `LAYOUT`, **`move_element` organ LAYOUT_ROW under LAYOUT**, put fields in the organ LAYOUT_CELL — do not leave organ row unused beside a new LAYOUT
5. STEPER_ELEMENT nodes under an existing STEPER_CONTAINER: N× `create_element`, **not** `create_nested_elements(STEPER_ELEMENT, [STEPER_ELEMENT…])`
6. Do **not** split username/password/button into separate executor tasks
7. Conditional visibility on a form field value → `create_condition_field_from_form` only — **no** mirrored component state / OnChange for that rule

### Example executor brief (orchestrator → componentExecutor)

```
component_id: <guid>
Build the form from the validated Tree JSON below.
Root parentElementId = existing root container guid from get_component_tree_overview.
Use englishName values from the plan. Do not create any element twice.
Load /skills/form-building/SKILL.md and /skills/layout-grid/SKILL.md first.

Tree JSON: { ... paste validated tree ... }
```

If the component root is empty, attach under the component's root element guid from `get_component_tree_overview`.

---

## Field count rules

| User request | Expected creates |
|--------------|------------------|
| Login form | 1× username TEXT_BOX, 1× password TEXT_BOX, 0–1× CHECK_BOX, 1× BUTTON |
| Registration | add fields only if explicitly requested (email, confirm password, etc.) |

If you see **more than one** element with the same semantic role after execution, stop and report — do not add more fields to "fix" it.

---

## LAYOUT repair (columns, spacing, rows)

When fixing layout on an **existing** form — load `/skills/layout-grid/SKILL.md` § *Fixing layout*.

Summary:

1. Plan the **target** Tree JSON for the full form layout → `validate_element_tree_plan` until valid.
2. **Scaffold first:** ensure `FORM_LOADER` → `LAYOUT` → `LAYOUT_ROW` → `LAYOUT_CELL` exists (create missing nodes; never add a second `FORM_LOADER`).
3. **Then place fields:** `move_element` into the correct `LAYOUT_CELL` guids — moving form fields is expected and fine.
4. Do **not** delete/create/move in a trial-and-error loop without a validated target tree.

---

## Anti-patterns (never do this)

- Creating username in task A and again in task B
- Calling `create_element` six times for six siblings under a **new** parent — use `create_nested_elements`
- `create_nested_elements(STEPER_ELEMENT, [STEPER_ELEMENT…])` under STEPER_CONTAINER (nests steps)
- Bare `create_element(FORM_LOADER)` then inventing custom children beside organ LAYOUT_ROW
- Leaving organ `LAYOUT_ROW`/`LAYOUT_CELL` empty while building a parallel `LAYOUT` sibling — reuse organ row (move under `LAYOUT`) or use `create_nested_elements` from the start
- `LAYOUT_ROW` directly under `STEPER_ELEMENT` / `FORM_LOADER` (must be `LAYOUT` → `LAYOUT_ROW` → `LAYOUT_CELL`)
- Creating a **second** `FORM_LOADER` to fix layout when one already exists — restructure the existing subtree
- Creating component state + OnChange solely so a form field can drive visibility — use `create_condition_field_from_form`
- LAYOUT repair by blind delete/move/create without a validated target Tree JSON
- Building the form before checking `find_component_elements` on a partially filled component
- Adding extra TEXT_BOX fields "just in case" the user might need them
- Delegating with prose-only briefs and no `Tree JSON:`

---

## After build

1. `sync_component_graph(component_id)`
2. `find_component_elements(component_id, element_type="TEXT_BOX")` — expect at most 2 for login
3. `invalidate_component_graph_cache(component_id)` (orchestrator only)
