---
name: element-registry
description: >-
  AppBuilder element registry contract. Load before creating, updating, or
  binding any element. Defines elementType schema, allowed children, and which
  tool sets static vs dynamic attributes vs dataSource vs dataList.
---

# Element Registry Contract

All element work **must** follow `elements_registry.json` (source of truth).
Query it via MCP before planning or mutating:

- `get_all_elements_data` — list all `elementType` names and descriptions
- `get_elementType_data(elementType, section)` — read one type; use `section: "full"` when unsure
- `search_element_types(query)` — semantic search when the type name is unclear

**Never invent** element types, attribute names, parent/child rules, or binding capabilities not in the registry.

## Form-building + layout-grid (always-on for Component Design)

For **Component Design** agents these are **always mandatory** — load on every session before planning or mutating the element tree, whether or not the user asked for a «form»:

1. `read_file` `/skills/form-building/SKILL.md`
2. `read_file` `/skills/layout-grid/SKILL.md`

- Every **data-entry** UI must start with **`FORM_LOADER`** as the form root.
- Any element with **`category: "FORM"`** (`TEXT_BOX`, `CHECK_BOX`, `DATE_PANEL`, `DROP_DOWN_LIST`, …) has **`requiresFormLoaderAncestor: true`** — it must be a **descendant** of `FORM_LOADER`, not a direct child of the component root.
- Typical tree: `FORM_LOADER` → `LAYOUT` → `LAYOUT_ROW` → `LAYOUT_CELL` → FORM fields.
- Multi-step: `FORM_LOADER` → `STEPER_CONTAINER` → `STEPER_ELEMENT` → `LAYOUT` → `LAYOUT_ROW` → `LAYOUT_CELL` → fields.
- Non-form screens that still use the grid must respect `LAYOUT` → `LAYOUT_ROW` → `LAYOUT_CELL`.

Use `validate_element_tree_plan(tree, check_attributes=true)` before `create_nested_elements` — plans with FORM fields outside `FORM_LOADER` or illegal LAYOUT hierarchy are invalid.

**Hard gate:** `create_element` / `create_nested_elements` / `paste_element` / `move_element` reject invalid parent/child and FORM-outside-FORM_LOADER at write time.

## Grid/table family (conditional hard trigger)

When the task creates, edits, repairs, or binds `GRID_CONTAINER`, `DATA_GRID`,
`DATA_GRID_ADVANCE`, any grid column, header, panel, or grid action button, load
`/skills/grid-building/SKILL.md` before planning. It defines:

- the required `GRID_CONTAINER` wrapper and exactly-one-grid rule
- standard vs advanced grid selection
- fixed-column, grouped-column, and cell-renderer hierarchy
- grid organ-template caveats and deterministic creation order

Do not treat `DATA_GRID` / `DATA_GRID_ADVANCE` as the 12-column `LAYOUT` grid; they
are table elements with a separate hierarchy.

## CARD_ELEMENT family (conditional hard trigger)

When the task creates, edits, repairs, or binds `CARD_ELEMENT`, or the user wants
a visual card/tile list mapped over a collection (not a table), load
`/skills/card-building/SKILL.md` before planning. It defines:

- CARD_ELEMENT as a list repeater/mapper with no chrome of its own
- children as the per-item template (must not be empty)
- required `dataList` binding and child bind-to-same-list-source rules
- Card vs Grid selection (`{englishName}Item` vs `$cell`)

Do not use `CARD_ELEMENT` for tabular rows — use the grid family instead.

## Copy / move (tree ops)

Load `/skills/element-tree-ops/SKILL.md` when duplicating or reparenting existing elements.

| Designer action | Tool            |
| --------------- | --------------- |
| Copy → Paste    | `paste_element` |
| Cut → Paste     | `move_element`  |

Always run `can_place_element` before paste/move.

## Embed another component

Load `/skills/component-embedding/SKILL.md` — use **`embed_component`**, not `create_element`.

Creates `controlType=PLACE_HOLDER`, `elementType=Custom`, `customComponentID=<embedded component guid>`.

## Data layers (do not mix)

| Layer                   | Registry field  | Where it lives                            | Designer UI        |
| ----------------------- | --------------- | ----------------------------------------- | ------------------ |
| Tree label              | `name`          | Element record                            | Tree sidebar       |
| Static props            | `static_attrs`  | `elementText.attrs`                       | Property tab       |
| Dynamic props           | `dynamic_attrs` | `elementText.attrs` + binding             | Property tab       |
| Initial / default value | `dataSource`    | Element record (`setValue*`)              | Public → منبع داده |
| List / options          | `dataList`      | Element record (`listValue*`)             | Public → لیست داده |
| Show / hide             | `visibility`    | `visibilityValue*` + `ComponentCondition` | Property → نمایش   |
| Disabled                | `enability`     | `enabilityValue*` + `ComponentCondition`  | Property → غیرفعال |
| Interaction events      | `events`        | Component events                          | Events tab         |

**Critical:** `display` / `disabled` are **not** `dynamic_attrs` when `visibility` / `enability` are supported — use `/skills/advanced-condition/SKILL.md` (3-step: `create_condition_field_from_*` → `set_element_condition_json` → `set_element_visibility_advanced_mode` / `set_element_enability_advanced_mode`).

## Registry fields

| Field                        | Meaning                                                                                                                              |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| `elementType`                | Registry type id (e.g. `BUTTON`, `TEXT_BOX`, `DATA_GRID`)                                                                            |
| `description`                | Purpose, when to use this element, and binding/structure notes (read via `get_elementType_data`)                                     |
| `selfClosing`                | `true` = no children; `false` = may have children                                                                                    |
| `childrenElementTypes`       | Allowed child types when not self-closing                                                                                            |
| `parentElementTypes`         | (when present) Allowed parent types                                                                                                  |
| `category`                   | Designer palette category (e.g. `FORM`, `LAYOUT`, `CONTAINER`)                                                                       |
| `requiresFormLoaderAncestor` | (when `true`) FORM input — must live under a `FORM_LOADER` ancestor                                                                  |
| `implementsElementType`      | (when present) Reuses another type's attrs/events (e.g. grid buttons → ICON_BUTTON)                                                  |
| `events`                     | `{ supported, kinds }` — element events (`ON_CLICK`, `ON_CHANGE`, …) for `create_element_event`                                      |
| `visibility`                 | `{ supported, modes?, reverseLabel? }` — show/hide wizard (not `dynamic_attrs.display`)                                              |
| `enability`                  | `{ supported, modes? }` — disabled wizard (not `dynamic_attrs.disabled`)                                                             |
| `static_attrs`               | Fixed props — `name`, `type`, `description`, optional `possibleValues`                                                               |
| `dynamic_attrs`              | Tree props that accept bindings (e.g. `title`, `loading`, `readOnly`)                                                                |
| `dataSource`                 | `{ supported, valueType?, description?, … }` — **initial/default** value binding (Public tab / منبع داده), **not** live two-way sync |
| `dataList`                   | `{ supported, valueType?, itemShape?, required?, description?, … }` — list binding                                                   |

Every `description` field (element, each attr, and binding blocks) is written for AI consumption: what the field means, when to use it, and how to bind it.

`get_elementType_data` sections include `events`, `visibility`, `enability`, `category`, and `implementsElementType` in addition to attrs and binding fields.

For advanced conditions (JsonLogic, event types, 3-step workflow) load `/skills/advanced-condition/SKILL.md`.

## Naming: elementType

Use registry spellings as returned by tools (e.g. `TEXT_BOX`, `DATA_GRID`, `STEPER_CONTAINER`). Prefer product spelling `STEPER_*` (not `STEPPER_*`).

Use `dataSource.supported` / `dataList.supported` for Public-tab binding capability — do not rely on a separate `publicTab` block.

### `childrenElementTypes` values

| Value                | Meaning                                   |
| -------------------- | ----------------------------------------- |
| `"ALL"`              | Any element type may be a child           |
| `["TypeA", "TypeB"]` | Only listed types                         |
| `[]`                 | No children (usually `selfClosing: true`) |

Before `create_element` / `create_nested_elements`:

1. Parent's `childrenElementTypes` allows the child `elementType`
2. Child's `parentElementTypes` (if defined) includes the parent
3. Parent is not `selfClosing: true`

## Binding rules (mandatory)

Read `get_elementType_data(elementType, "full")` before any binding.

### 1. Static attributes

| Registry       | Tool                                                                             |
| -------------- | -------------------------------------------------------------------------------- |
| `static_attrs` | `update_element_attrs` or `attrs` on `create_element` / `create_nested_elements` |

Only keys declared in `static_attrs` may be set as static attrs.

### Tree label (display name)

| Field  | Tool                                      |
| ------ | ----------------------------------------- |
| `name` | `update_element_name(element_guid, name)` |

Does **not** change `englishName`, attrs, or style — designer tree display name only (any language).

### 2. Dynamic attributes (Property tab bindings)

| Registry        | Tools (pick one by source)                                                |
| --------------- | ------------------------------------------------------------------------- |
| `dynamic_attrs` | `connect_element_dynamic_attr_to_state`                                   |
|                 | `connect_element_dynamic_attr_to_property`                                |
|                 | `connect_element_dynamic_attr_to_form` (`formLoaderId` + `formElementId`) |
|                 | `connect_element_dynamic_attr_to_constant` (string literal in code)       |
|                 | `connect_element_dynamic_attr_to_program_assistant` (raw code / Formula)  |

- `dynamicParameter` **must** be a name from `dynamic_attrs` for that `elementType`
- Optional `propertyKey` on state/property bindings → nested field key in `parameterValue` (e.g. `"title"`)
- Form binding needs **two** guids: `formLoaderId` (FORM_LOADER) and `formElementId` (field inside the form)
- Re-binding the same `dynamicParameter` **updates** the existing row (not a second create)
- **Never** use `update_element_attrs` for dynamic attrs
- **Prefer** `_to_state` / `_to_property` / `_to_form` / `_to_constant` over `_to_program_assistant`. Program Assistant (`Formula`) embeds raw code (not a string literal) but leaves the designer wizard — use only for special cases the wizard cannot express. Same rule as `set_event_operation_input_program_assistant`.

### 3. dataSource (Public tab — منبع داده)

Only when `dataSource.supported === true`.

**Hard storage boundary — applies to every element type:**

- `dataSource` is a separate registry/binding layer stored on the component
  element record (`setValue*`). It is **not** an `elementText.attrs` key.
- Never put `attrs.dataSource` in Tree JSON, `create_element`,
  `create_nested_elements`, or `update_element_attrs`.
- Create the element using only listed `static_attrs`; after its GUID exists,
  bind it with the appropriate `connect_element_data_source_*` tool.
- This applies equally to display elements such as `TYPOGRAPHY` and editable
  form controls. `dataSource.supported: true` means the binding tools are
  available; it does not add `"dataSource"` to `static_attrs`/`dynamic_attrs`.

**Critical — dataSource is the initial/default value, not the live controlled value:**

| React / HTML analogy               | AppBuilder `dataSource`                                                                     |
| ---------------------------------- | ------------------------------------------------------------------------------------------- |
| `<input defaultValue={…} />`       | `connect_element_data_source_*` — sets **initial** display from state/property/API/constant |
| `<input value={…} onChange={…} />` | **Not** what dataSource does — there is no automatic write-back                             |

- `dataSource` maps to **`defaultValue`**, not **`value`**. It seeds the element once from the bound source; user edits do **not** automatically update that source.
- Inside a `FORM_LOADER`, the field's **current live value** is usually held by the FORM_LOADER's internal **react-hook-form** state. If an operation just needs "the value right now", prefer reading it with `set_event_operation_input_from_form(...)` instead of first mirroring it into component state.
- When `dataSource` is bound to **component state** (or property) and the user must be able to edit the field, you **must also** wire an element **`OnChange`** event that updates the same state — see `/skills/component-events/SKILL.md` (dataSource + OnChange workflow).
- Read-only / display-only elements (TYPOGRAPHY, IMAGE_BOX `src` from API on load) may need only `dataSource`. Editable FORM fields (`TEXT_BOX`, `CHECK_BOX`, `DROP_DOWN_LIST`, …) bound to component state almost always need **dataSource + OnChange → set state**.
- Do **not** create component state for every form field by default. Add component state when that value must be reused outside the form — see `/skills/advanced-condition/SKILL.md` for condition operands.

| Source             | Tool                                                                                       |
| ------------------ | ------------------------------------------------------------------------------------------ |
| Component property | `connect_element_data_source_to_property`                                                  |
| Component state    | `connect_element_data_source_to_state`                                                     |
| Constant           | `connect_element_data_source_to_constant` (string literal in code)                         |
| Program Assistant  | `connect_element_data_source_to_program_assistant` (raw code / Formula)                    |
| API output field   | `connect_element_data_source_to_api` (`componentApiId` from `list_component_api_services`) |

- **Prefer** `_to_state` / `_to_property` / `_to_constant` / `_to_api` over `_to_program_assistant`. Program Assistant (`setValueModel=Formula`) embeds raw code (not a string literal) but leaves the designer wizard — use only for special cases. Same rule as `connect_element_dynamic_attr_to_program_assistant`.

Examples: TEXT_BOX initial text, SWITCH initial on/off, DropDown initial selection, TYPOGRAPHY display text, IMAGE_BOX `src`, HYPER_LINK `href`.

For programmatic writes into a field inside `FORM_LOADER`, use `create_event_operation_set_form_field(...)` (see `/skills/component-events/SKILL.md`) instead of assuming `dataSource` is a live controlled value.

For API dataSource: attach API with `add_api_to_component` first; pass `componentApiId` (run-query guid), not app-level `apiId`. Resolve output parameters via `get_component_api_service` → `remoteApiId` → `get_api_parameter_list`.

If `dataSource.supported === false`, **do not** call dataSource tools.

### 4. dataList (Public tab — لیست داده)

Only when `dataList.supported === true`.

| Source              | Tool                                                                                                                                                                                           |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Component state     | `connect_element_data_list_to_state` — state must be a **list of objects**; pass `valueFieldEnglishName` (id/value) and `labelFieldEnglishName` (display). Stored in `listValueConstant` JSON. |
| Constant JSON array | `connect_element_data_list_to_constant` (static JSON constant)                                                                                                                                 |
| Program Assistant   | `connect_element_data_list_to_program_assistant` (raw code / Formula → evaluates to list)                                                                                                      |
| API output          | `connect_element_data_list_to_api` (`componentApiId` from `list_component_api_services`)                                                                                                       |

- **Prefer** `_to_state` / `_to_constant` / `_to_api` over `_to_program_assistant`. Program Assistant (`listValueModel=FORMULA`) embeds raw code in `listValueConstant` but leaves the designer wizard — use only for special cases. Same rule as `connect_element_data_source_to_program_assistant`.

For API list binding:

- `componentApiId` — component run-query guid (`add_api_to_component` / `list_component_api_services`), **not** app-level `apiId`
- `listParameterId` → `listValueListRemoteApiParameterId` (OUTPUT list/array parameter)
- `valueParameterId` → `listValueRemoteApiParameterId` (child field: value/id inside each list item)
- `labelParameterId` → `listValueDisplayRemoteApiParameterId` (child field: label/display inside each list item)

Examples: DropDown `options`, DATA_GRID rows, TREE_VIEW nodes, Chart series.

If `dataList.supported === false`, **do not** call dataList tools.

## Decision workflow

```
get_elementType_data(type, "full")
│
├─ Set fixed prop?        → static_attrs  → update_element_attrs / create attrs
├─ Set style?             → update_element_style(guid, style, location)  # location required
├─ Set validation?        → update_element_validation
├─ Bind tree prop?        → dynamic_attrs → connect_element_dynamic_attr_*
├─ Initial/default value? → dataSource    → connect_element_data_source_*  (if supported)
│                          └─ editable + bound to state? → also OnChange → set state (component-events skill)
└─ List / options / rows? → dataList      → connect_element_data_list_*      (if supported)
```

## Common patterns

| elementType                       | dataSource                        | dataList     | dynamic_attrs (examples)                                   |
| --------------------------------- | --------------------------------- | ------------ | ---------------------------------------------------------- |
| SWITCH                            | boolean on/off                    | —            | `title`                                                    |
| TEXT_BOX                           | initial input text (defaultValue) | —            | `title`, `loading`, `readOnly`                             |
| DROP_DOWN_LIST                      | initial selected `{id,label}`     | options list | `title` — current value usually read from FORM_LOADER state |
| RADIO_LIST                         | initial selected option           | options list | `title` — current value usually read from FORM_LOADER state |
| BUTTON                            | —                                 | —            | `children`, `title`, `loading`                             |
| ALERT                             | —                                 | —            | `title`, `children`                                        |
| CARD_ELEMENT                       | — (unsupported on card itself)    | required map source | children = per-item template; bind child values to **same** list source → `{englishName}Item` (never `$cell`); load `/skills/card-building/SKILL.md` |
| TREE_VIEW / PIE_CHART               | —                                 | items/data          | —                                                          |
| TYPOGRAPHY                        | display content                   | —            | `title`                                                    |

## Workflow (always)

1. Identify every `elementType` you will create or modify
2. For each: `get_elementType_data(..., "full")`
3. Plan tree using `childrenElementTypes` / `parentElementTypes` / `selfClosing`
4. Create elements; set `static_attrs` via create/update
5. If `dataSource.supported` → bind with `connect_element_data_source_*` (initial value only)
6. If step 5 bound an **editable** field to state/property → add **`OnChange`** event + **`create_event_operation_set_state`** (or property equivalent) so user input writes back — dataSource alone is not enough
7. If `dataList.supported` → bind with `connect_element_data_list_*`
8. For each `dynamic_attrs` binding → `connect_element_dynamic_attr_*`
9. If `events.supported` → plan `eventKind` from `events.kinds`; after create use `get_element_event_kinds` + `create_element_event` (see component-events skill)
10. If `visibility.supported` and conditional show/hide needed → advanced-condition skill (Visibility workflow)
11. If `enability.supported` and conditional disabled needed → advanced-condition skill (Enability workflow)
12. If a key is not in `static_attrs`, `dynamic_attrs`, and not covered by dataSource/dataList/visibility/enability, **stop** — do not set it
