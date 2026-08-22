---
name: advanced-condition
description: JsonLogic advanced conditions (AdvancedCondition) — condition fields + ComponentCondition JSON + element binding + event operation conditional execution.
---

# Advanced Condition

**Advanced conditions** use the designer `AdvanceCondition` / Query Builder. Logic is stored as **JsonLogic** in `tbl_ComponentCondition.conditionJson` — **not** in `elementText.attrs`.

We only support **`AdvancedCondition`** mode (not simple ENTITY_OPERATION / FORMULA wizards).

## Critical rules (read before authoring)

1. **Never** put a bare condition GUID inside `var`.
2. **Always** call `build_condition_var(condition_guid, label, type)` and paste the returned `varReference` into JsonLogic.
3. Inside `var`, `conditionValueType` is **UPPERCASE** (`TEXT`, `NUMBER`, `BOOLEAN`, `LIST`) — matches designer storage, not the MCP tool enum casing.
4. Top level must be a **group**: `{"and":[...]}` **or** `{"or":[...]}` — never a bare comparison (`==`, `!=`, …) directly at the root. For a single rule, wrap it in `and` or `or` with one child.
5. `label` in `var` is the human-readable operand name (e.g. state display name «وضعیت تاهل»), not the GUID.

## Common mistakes

| Wrong                                            | Why                                                              |
| ------------------------------------------------ | ---------------------------------------------------------------- |
| `{"var":"a556d232-ec80-f111-8310-0050569978c0"}` | `var` must be a **stringified JSON object**, not a bare GUID     |
| `{"==":[{"var":"..."},"married"]}`               | Missing top-level group — need `and` or `or` at root             |
| `{"conditionValueType":"Text",...}` inside `var` | Use `TEXT` (uppercase) inside stored `var` JSON                  |
| Skipping `build_condition_var`                   | Easy to produce invalid `var` shape — always use the tool output |
| Wrong operand tool for the value source          | Match operand to where the value actually lives — see table below |
| Creating component state + OnChange only so a form field can drive visibility/enability | Prefer `create_condition_field_from_form` — no mirrored state |
| Omitting `form_loader_id` or `form_field_element_id` | Both are **required** strings — never null/omit |

## Operand sources

Pick the `create_condition_field_from_*` tool that matches **where the compared value lives**:

| Source | Tool | `conditionValueModel` |
| ------ | ---- | ----------------------- |
| FORM field inside `FORM_LOADER` (current value) | `create_condition_field_from_form` | `FormControl` |
| Component state | `create_condition_field_from_state` | `ComponentState` |
| Component input property | `create_condition_field_from_property` | `ComponentProperty` |
| API output | `create_condition_field_from_api` | `RemoteApiOperation` |
| Public Data (App Store) property | `create_condition_field_from_app_store` | `AppStore` |
| Program Assistant (raw code) | `create_condition_field_from_program_assistant` | `Formula` (`conditionValueCondition` = code) |

**Prefer** `_from_form` / `_from_state` / `_from_property` / `_from_api` / `_from_app_store` over `_from_program_assistant`. Conditions have **no** Constant/Static operand tool — Program Assistant is the free-form code path (`conditionValueModel=Formula`, `conditionValueCondition=code`). It leaves the designer wizard; use only when wizard sources cannot express the operand.

**Hard rule for form-driven visibility/enability:** when the compared value is a FORM control inside `FORM_LOADER` (CHECK_BOX, DROP_DOWN_LIST, TEXT_BOX, …), **always** use `create_condition_field_from_form`. Do **not** create component state, `OnChange`, or `create_event_operation_set_state` just to feed the condition. Fall back to state only when the value already lives in component state for broader non-form logic.

`create_condition_field_from_form` **keyword parameters** (use these exact names):

| Param | Required | Meaning |
| ----- | -------- | ------- |
| `component_id` | yes | Component guid |
| `form_loader_id` | yes | FORM_LOADER guid → `conditionValueFormElementId` |
| `form_field_element_id` | yes | Source FORM field guid → `conditionValueCompElementId` |
| `condition_value_type` | no | `Text` / `Boolean` / `Number` / `List` (default `Text`) |
| `component_element_id` | no | Element the condition applies to (visibility/enability target) |

`form_loader_id` and `form_field_element_id` are required non-null strings — do not omit or pass empty.

Read the operand from the form when the compared value is a form control's live input. Use state/property/API when that is where the value actually lives. See `/skills/form-building/SKILL.md`.

## Three-step product workflow (order matters)

Example: conditional **visibility** on element `21cb7877-…`.

### Step 1 — Condition fields (`condition-server`)

Create one `TblCondition` record per Query Builder operand via one of:

- `create_condition_field_from_state` — `ComponentState`
- `create_condition_field_from_property` — `ComponentProperty`
- `create_condition_field_from_api` — `RemoteApiOperation`
- `create_condition_field_from_form` — `FormControl` (read current value from a field inside `FORM_LOADER`)
- `create_condition_field_from_app_store` — `AppStore` (Public Data property)
- `create_condition_field_from_program_assistant` — `Formula` (`conditionValueCondition` = raw code; prefer wizard sources above)

```json
// create_condition_field_from_state(component_id, state_id, "Text", component_element_id)
{
  "componentId": "6b374618-fe72-f111-b8a4-00505699d692",
  "componentElementId": "21cb7877-02c0-419f-b05c-08ded50886e5",
  "conditionValueModel": "ComponentState",
  "conditionValueStateId": "46f1912f-0ded-4c70-393d-08ded809386d",
  "conditionValue": "Conditional",
  "conditionValueType": "Text"
}
```

Response `data` is the **condition guid** — use it in `build_condition_var`.

Form operand — use `create_condition_field_from_form` (FORM_LOADER + form field element). Response `data` is the condition guid for `build_condition_var`.

### Step 2 — JsonLogic (`condition-server`)

Build `conditionJson` referencing those guids inside JsonLogic `var` as a **stringified JSON object**:

```json
{
  "or": [
    {
      "NOT_EXIST": {
        "var": "{\"conditionValueType\":\"Text\",\"guid\":\"2dcb345d-e575-f111-b8a5-00505699d692\",\"label\":\"لبلیب\"}"
      }
    },
    {
      "!=": [
        {
          "var": "{\"conditionValueType\":\"Text\",\"guid\":\"e5539d6a-e575-f111-b8a5-00505699d692\",\"label\":\"لبلیب\"}"
        },
        null
      ]
    }
  ]
}
```

Save with `set_element_condition_json(component_id, element_guid, "Visibility", condition_json)`.

Use `build_condition_var` or `get_condition_contract` for the `var` string format.

### Step 3 — Element binding (`element-server`, **last**)

`set_element_visibility_advanced_mode` — binds visibility to AdvancedCondition (conditional + advanced model; clears simple wizard fields). Optional `visibility_value_action`: `VISIBLE` | `NONVISIBLE` (default `VISIBLE`).

For **disabled** rules: use `eventType=Enability` in step 2, then `set_element_enability_advanced_mode` in step 3.

## Example — state equals literal

Show element when state «نام کاربری» equals `"ali"`:

1. `create_condition_field_from_state(component_id, state_id, "Text", component_element_id=element_guid)` → `conditionGuid`
2. `build_condition_var(conditionGuid, "نام کاربری", "Text")` → copy `varReference` exactly into JsonLogic (single rule — `and` or `or` at top level):
   `{"and":[{"==": [{"var": "<varReference>"}, "ali"]}]}` or `{"or":[{"==": [{"var": "<varReference>"}, "ali"]}]}`
3. `set_element_condition_json(component_id, element_guid, "Visibility", condition_json)`
4. `set_element_visibility_advanced_mode(component_id, element_guid, visibility_value_action="Visible")`

## Example — form checkbox controls field visibility

Form inside `FORM_LOADER`: show a field (e.g. children count) only when a `CHECK_BOX` (e.g. «متاهل هستم») is checked.

Operand is the checkbox's **current form value** — use `create_condition_field_from_form`, not component state:

```text
create_condition_field_from_form(
  component_id=<component_id>,
  form_loader_id=<FORM_LOADER guid>,
  form_field_element_id=<checkbox guid>,
  condition_value_type="Boolean",
  component_element_id=<target field guid>
)  → conditionGuid
```

Then:

1. `build_condition_var(conditionGuid, "<checkbox label>", "Boolean")` → `varReference`
2. `condition_json = {"and":[{"==":[{"var":"<varReference>"}, true]}]}`
3. `set_element_condition_json(component_id, target_element_guid, "Visibility", condition_json)`
4. `set_element_visibility_advanced_mode(component_id, target_element_guid, visibility_value_action="Visible")`

Same pattern for DROP_DOWN_LIST / TEXT_BOX — pick `condition_value_type` to match the control (`Text`, `List`, …) and compare the literal the control stores.

**Never** invent `maritalStatus` / `isMarried` component state + OnChange just for this visibility rule.

## Event operation — conditional execution (اجرای مشروط)

Run an event operation (alert, API, set state, …) **only when** JsonLogic is true.

**Steps 1–2** are the same (`create_condition_field_from_*` → `build_condition_var`). **Step 3** attaches JsonLogic to the **operation**, not an element:

```text
# 1. One operand per compared value — pick the matching create_condition_field_from_*
create_condition_field_from_*(...)  → conditionGuid

# 2. Build var (never bare GUID)
build_condition_var(conditionGuid, "<label>", "<type>")  → varReference

# 3. JsonLogic — top level must be and OR or
condition_json = {"and":[{ "<operator>": [{"var":"<varReference>"}, <literal>] }]}

# 4. Attach to operation (optional condition_json on create, or update later)
create_event_operation_alert(event_guid, ..., condition_json=json.dumps(condition_json))
```

Or set later: `update_event_operation(operation_guid, component_id, condition_json=...)`.

Clear conditional execution: `update_event_operation(..., have_condition=false)`.

**Do not confuse with** `create_event_operation_condition` — that creates an **if/else branch node** (`OnSuccess` / `OnError` children). Conditional execution **gates** a single operation; see `/skills/component-events/SKILL.md`.

## Example — two conditions (AND)

Show element when state «سن» > 18 **and** state «کشور» equals `"IR"`:

1. Create two condition fields → `ageConditionGuid`, `countryConditionGuid`
2. `build_condition_var(ageConditionGuid, "سن", "Number")` → `ageVar`
3. `build_condition_var(countryConditionGuid, "کشور", "Text")` → `countryVar`
4. JsonLogic:

```json
{
  "and": [
    {
      ">": [{ "var": "<ageVar>" }, 18]
    },
    {
      "==": [{ "var": "<countryVar>" }, "IR"]
    }
  ]
}
```

## Example — two conditions (OR)

Show when state is empty **or** equals `"guest"`:

```json
{
  "or": [
    {
      "NOT_EXIST": {
        "var": "<varReference from build_condition_var>"
      }
    },
    {
      "==": [{ "var": "<varReference from build_condition_var>" }, "guest"]
    }
  ]
}
```

## Storage model

| Piece           | Where                                                                                 |
| --------------- | ------------------------------------------------------------------------------------- |
| Operand fields  | `TblCondition` — `create_condition_field_from_state` / `_from_property` / `_from_api` / `_from_form` / `_from_program_assistant` |
| JsonLogic       | `ComponentCondition.conditionJson` — `set_element_condition_json`                     |
| Visibility slot | `eventType=Visibility` + `componentElementID`                                         |
| Enability slot  | `eventType=Enability` + `componentElementID`                                          |
| Element mode    | `visibilityValue*` / `enabilityValue*` on element — element-server step 3             |

## Per-element registry

- Per element: `visibility` / `enability` (`supported`, `modes` when supported).
- **Never** use `connect_element_dynamic_attr_*` for `display` / `disabled` when `visibility` / `enability` are supported.

## Tools

### condition-server (`/condition`)

| Tool                                                                                   | Use                                                                               |
| -------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- |
| `get_condition_contract()`                                                             | Workflow, JsonLogic shape, `var` reference format                                 |
| `build_condition_var(guid, label, type)`                                               | **Required** — build one `var` string; never hand-author `var`                    |
| `create_condition_field_from_state(component_id, state_id, …)`                         | Operand from component state; optional `state_property_key` (e.g. `"name"`)       |
| `create_condition_field_from_property(component_id, property_id, …)`                   | Operand from input property; optional `property_field_key` (nested key, not GUID) |
| `create_condition_field_from_api(component_id, component_api_id, parameter_api_id, …)` | Operand from component API output                                                 |
| `create_condition_field_from_form(component_id, form_loader_id, form_field_element_id, …)` | Operand from current FORM control value inside `FORM_LOADER`                    |
| `create_condition_field_from_program_assistant(component_id, code, …)`                | Operand via Formula / Program Assistant (`conditionValueCondition` = code); prefer wizard sources |
| `get_condition_field(guid)`                                                            | Read one condition record                                                         |
| `delete_condition_field(guid)`                                                         | Remove operand                                                                    |
| `get_element_condition_json(component_id, element_guid, event_type)`                   | Read saved JsonLogic (`get_element_condition_json`)                             |
| `set_element_condition_json(...)`                                                      | Save JsonLogic (step 2)                                                           |
| `clear_element_condition_json(...)`                                                    | Clear JSON only                                                                   |

### element-server (`/element`)

| Tool                                                               | Use                   |
| ------------------------------------------------------------------ | --------------------- |
| `set_element_visibility_advanced_mode(component_id, element_guid)` | Step 3 for visibility |
| `set_element_enability_advanced_mode(component_id, element_guid)`  | Step 3 for enability  |

### `event_type` values

`Visibility`, `Enability`, `Required`, `Min`, `Max`, `MinLength`, `MaxLength`, `Pattern`, `StyleCondition`, `RelatedComponentvalue`

## `condition_json` format

**JsonLogic** (react-awesome-query-builder `jsonLogicFormat`) — **not** the UI tree (`type: "group"`, `children1`).

Each operand in the tree becomes a `TblCondition` row; its guid appears inside `var` as:

```json
{ "conditionValueType": "TEXT", "guid": "<condition-guid>", "label": "<label>" }
```

**Checklist before `set_element_condition_json`:**

- [ ] Called `build_condition_var` for every operand
- [ ] Each `var` value is the full `varReference` string (not bare GUID)
- [ ] Top-level key is `and` **or** `or` (never a bare `==` / `!=` / … at root)
- [ ] `conditionValueType` inside `var` is UPPERCASE (`TEXT`, not `Text`)

Call `get_condition_contract()` before authoring complex rules.
