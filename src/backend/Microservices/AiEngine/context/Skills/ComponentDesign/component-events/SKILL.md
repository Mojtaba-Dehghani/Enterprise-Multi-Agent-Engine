---
name: component-events
description: Create and manage component events and focused event-operation tools via event-server.
---

# Component Events & Operations (event-server)

## Layer 1 — Events (رخداد)

| Category | Create tool |
| -------- | ----------- |
| Load | `create_component_load_event` |
| Update | `create_component_value_change_event` |
| Element | `create_element_event` (+ `get_element_event_kinds` first) |

## FORM_LOADER current values (react-hook-form)

When a field lives inside `FORM_LOADER`, its **current live value** is stored in the FORM_LOADER's internal **react-hook-form** state.

`set_event_operation_input_from_form(...)` reads from that **current form state**, not from `dataSource` and not necessarily from component state.

So for many event-operation inputs, you can use the form value directly and **do not need to create a mirrored component state** first.

Typical cases that should read directly from form state:

- API call input from a textbox inside the current form
- set-state input whose source is the just-edited field
- alert / navigate / property call inputs that need the current typed value

Use component state only when the value must also participate in broader component logic outside the form.

## dataSource + user input (منبع داده ≠ مقدار زنده)

**`dataSource` (منبع داده) sets the element's initial/default value only** — like React `defaultValue`, not `value`. Binding `connect_element_data_source_to_state` does **not** keep state in sync when the user types.

When an editable field's `dataSource` is bound to **component state** (or property), you **must** also handle **`OnChange`** (or the appropriate `events.kinds` entry) to write the new value back:

| Step | What |
| ---- | ---- |
| 1 | `connect_element_data_source_to_state(element_guid, state_id)` — initial display from state |
| 2 | `create_element_event(element_guid, eventKind="OnChange")` → `event_guid` |
| 3 | `create_event_operation_set_state(event_guid, state_id, parent_operation_guid="Root", branch="Root")` |
| 4 | `sync_event_operation(operation_guid)` → `list_event_operation_inputs` → wire the value input with `set_event_operation_input_from_form(input_guid, formLoaderId, formElementId=element_guid)` |

For FORM fields inside `FORM_LOADER`, step 4 reads the field's **current** value from react-hook-form state after change. Without step 2-4, component state stays at its old value while the UI shows user input.

**Do not assume** `dataSource` alone gives two-way binding. Display-only elements may need only `dataSource`; editable inputs bound to component state need **dataSource + OnChange → set state**.

See `/skills/element-registry/SKILL.md` § dataSource.

## Layer 2 — Operations (عملیات)

**Pick the tool that matches the user intent — do NOT use a generic create with operationType.**

Every create/list tool requires **`parent_operation_guid`** and **`branch`** (never null):

| Field | Values |
| ----- | ------ |
| `parent_operation_guid` | `"Root"` (event-level) or parent operation GUID |
| `branch` | `"Root"` (main list) \| `"OnSuccess"` \| `"OnError"` |

Do **not** use JSON `null` or the string `"None"` for branch — use `"Root"`.

### Conditional execution (اجرای مشروط) on any operation

Any operation (alert, API call, set state, …) can run **only when a JsonLogic condition is true**:

- Pass optional **`condition_json`** on **create** (`create_event_operation_*`) — sets `haveCondition=true`.
- Or **`update_event_operation(operation_guid, component_id, condition_json=...)`** after create.
- To remove: `update_event_operation(..., have_condition=false)` (not valid on `Condition`-type branch nodes).

**Not the same as** `create_event_operation_condition`:
| | Conditional execution | Condition branch (`Condition` op) |
| - | --------------------- | --------------------------------- |
| Purpose | Gate one operation (run if true) | If/else tree node with `OnSuccess` / `OnError` children |
| Tool | Any `create_event_operation_*` + `condition_json` | `create_event_operation_condition` |
| `haveCondition` | `true` when `condition_json` set | always `true` |

**JsonLogic workflow** (load `/skills/advanced-condition/SKILL.md`):

```text
# 1. Operand — pick create_condition_field_from_* matching the value source
create_condition_field_from_*(...)  → conditionGuid

# 2. Build var string (never bare GUID)
build_condition_var(conditionGuid, "<label>", "<type>")  → varReference

# 3. JsonLogic — top level must be and OR or
condition_json = {"and":[{ "<op>": [{"var":"<varReference>"}, <literal>] }]}

# 4. Create gated operation
create_event_operation_alert(
  event_guid,
  parent_operation_guid="Root",
  branch="Root",
  condition_json=json.dumps(condition_json),
)
```

| User intent | Tool | Required params |
| ----------- | ---- | --------------- |
| نمایش پیغام | `create_event_operation_alert` | `event_guid`, `parent_operation_guid` |
| تاییدیه | `create_event_operation_confirm` | `event_guid`, `parent_operation_guid` |
| رفتن به آدرس | `create_event_operation_navigate` | `event_guid`, `parent_operation_guid` |
| دانلود فایل | `create_event_operation_download` | `event_guid`, `parent_operation_guid` |
| **تغییر متغیر** | `create_event_operation_set_state` | `event_guid`, `state_id`, `parent_operation_guid` |
| **فراخوانی API** | `create_event_operation_call_api` | `event_guid`, `componentApiId`, `parent_operation_guid` |
| **فراخوانی تابع JS** | `create_event_operation_call_javascript` | `event_guid`, `javascript_function_id`, `parent_operation_guid` |
| **فراخوانی پارامتر کامپوننت** (Function property) | `create_event_operation_call_property` | `event_guid`, `property_id`, `parent_operation_guid` |
| ارسال فرم | `create_event_operation_submit_form` | `form_element_id`, `parent_operation_guid` |
| مقداردهی فیلد فرم | `create_event_operation_set_form_field` | `form_element_id`, `field_element_id`, `parent_operation_guid` |
| پاک کردن فیلد | `create_event_operation_clear_form_field` | same |
| اعتبارسنجی فرم | `create_event_operation_validate_form` | `form_element_id`, `field_element_ids`, `parent_operation_guid` |
| شرط if/else (شاخه) | `create_event_operation_condition` | `event_guid`, `condition_json`, `parent_operation_guid` |
| چاپ | `create_event_operation_print` | `element_id`, `parent_operation_guid` |
| App Store / داده عمومی (mutate) | `create_event_operation_app_store` | `app_store_id`, `method_id`, `parent_operation_guid` |

All `create_event_operation_*` tools (except the Condition branch tool where `condition_json` is required) accept optional **`condition_json`** for conditional execution.

Resolve GUIDs first:
- `state_id` → `list_component_states`
- `componentApiId` → `list_component_api_services` / `add_api_to_component`
- `javascript_function_id` → `list_javascript_functions` / `create_javascript_function`
- `property_id` (Function only) → `list_component_properties(componentId, parameterType="FUNCTION")`
- `app_store_id` / `method_id` → `list_app_stores` / `list_app_store_methods` (app-store-server); see `/skills/app-store-public-data/SKILL.md`

### Call Javascript function — `create_event_operation_call_javascript`

Runs a Javascript function defined on this component (designer event kind `RUN_QUERY`) via `create_event_operation_call_javascript`.

```text
# 1. Create or resolve the function (component-server)
create_javascript_function(componentID, name, englishName, javaScriptCode)
# → javascript_function_id (run-query guid)
# optional: create_javascript_function_parameter(...)

# 2. Call it from an event
create_event_operation_call_javascript(
  event_guid,
  javascript_function_id,
  parent_operation_guid="Root",
  branch="Root",
)

# 3. Wire inputs
sync_event_operation(operation_guid)
list_event_operation_inputs(operation_guid)
# → set_event_operation_input_from_* for each param
```

Not the same as `create_event_operation_call_property` (Function **property**) or `create_event_operation_call_api` (RemoteApi).

### Condition if/else — `create_event_operation_condition`

Adds a **Condition** operation node. The user picks AdvancedCondition JsonLogic for `condition_json`, then nests other operations as children:

| branch | Meaning |
| ------ | ------- |
| `OnSuccess` | **if** — condition is true |
| `OnError` | **else** — condition is false |

```text
# 1. Build AdvancedCondition JsonLogic (same as visibility)
create_condition_field_from_*(...)  → conditionGuid
build_condition_var(conditionGuid, "<label>", "<type>")  → varReference
condition_json = {"and":[{ "==": [{"var":"<varReference>"}, <literal>] }]}

# 2. Create the if/else node
create_event_operation_condition(
  event_guid,
  condition_json=json.dumps(condition_json),
  parent_operation_guid="Root",
  branch="Root",
)  # → condition_op_guid

# 3. Add operations under if / else
create_event_operation_alert(
  event_guid, parent_operation_guid=condition_op_guid, branch="OnSuccess", ...
)
create_event_operation_set_state(
  event_guid, state_id=..., parent_operation_guid=condition_op_guid, branch="OnError", ...
)
```

Load `/skills/advanced-condition/SKILL.md` for operand tools and JsonLogic rules.

Do **not** confuse with optional `condition_json` on another operation (اجرای مشروط) — that only gates **one** operation and does not create if/else children.

### فراخوانی پارامتر کامپوننت — `create_event_operation_call_property`

Invokes a component **property** whose `parameterType` is **`Function`** (designer: «فراخوانی پارامتر کامپوننت» / `CALL_FUNCTION_PROPERTY`).

```text
# 1. Ensure Function property exists (schemaJson = function inputs)
create_component_property(
  componentId=...,
  name="...",
  englishName="onSave",
  parameterType="FUNCTION",
  schemaJson='[{"key":"id","type":"STRING"},{"key":"force","type":"BOOLEAN"}]'
)

# 2. Create the operation on an event
create_event_operation_call_property(
  event_guid,
  property_id,              # Function property guid
  parent_operation_guid="Root",
  branch="Root",
)

# 3. Wire inputs (same pattern as call_api)
sync_event_operation(operation_guid)
list_event_operation_inputs(operation_guid)
# → set_event_operation_input_from_* for each input
```

Do **not** use this for Object/Array/String properties — only Function. For Object/Array schema see `/skills/states-and-props/SKILL.md` § `schemaJson`.

### Set / read form field values

`FORM_LOADER` owns the live field values. Use the form-aware tools before inventing extra state:

- **Read current value from form** for an operation input:
  `set_event_operation_input_from_form(input_guid, formLoaderId, formElementId, parameterValue?)`
- **Write a value into a form field from outside**:
  `create_event_operation_set_form_field(event_guid, form_element_id=formLoaderId, field_element_id=targetFieldGuid, ...)`

Use `create_event_operation_set_form_field` when another event must programmatically fill a field inside the form. This updates the target FORM control through the FORM_LOADER flow rather than requiring a dedicated mirrored state for that field.

### Call API — `create_event_operation_call_api`

```text
create_event_operation_call_api(
  event_guid,                 # required
  componentApiId,             # required — component run-query guid
  parent_operation_guid,      # required — "Root" or parent GUID
  branch,                     # required — "Root" | "OnSuccess" | "OnError"
  name?                       # optional display name
)
```

Rules:
- Pass **`componentApiId` only** — the guid returned by `add_api_to_component` / listed by `list_component_api_services`.
- Do **not** pass app-level `apiId`, `service_id`, or `remote_api_id`. The tool resolves `remoteApiId` from the component binding.
- If the API is not on the component yet: `list_apis` → `add_api_to_component(..., apiId=...)` → use the returned **`componentApiId`**.

After create: `sync_event_operation(operation_guid)` → `list_event_operation_inputs` → `set_event_operation_input_*`.

## Layer 3 — Operation inputs

```text
list_event_operation_inputs(operation_guid)  # → input guid per row
set_event_operation_input_static(input_guid, value)
set_event_operation_input_program_assistant(input_guid, code)
set_event_operation_input_from_state(input_guid, state_id, propertyKey?)
set_event_operation_input_from_property(input_guid, property_id, propertyKey?)
set_event_operation_input_from_api(input_guid, componentApiId, api_output_parameter_id)
set_event_operation_input_from_form(input_guid, formLoaderId, formElementId, parameterValue?)
set_event_operation_input_from_app_store(input_guid, app_store_id, app_store_property_id, propertyKey?)
```

**Static vs Program Assistant**

| Tool | Upstream | How `parameterValue` appears in generated code |
| ---- | -------- | ---------------------------------------------- |
| `set_event_operation_input_static` | `STATIC_VALUE` | Always a **string literal** — e.g. `true` → `'true'` |
| `set_event_operation_input_program_assistant` | `Formula` | Inserted **as raw code** — e.g. `true` → `true` (boolean) |

**Prefer wizard tools first.** State / property / API / form / App Store / static bindings all have dedicated tools (`_from_state`, `_from_property`, `_from_api`, `_from_form`, `_from_app_store`, `_static`). Program Assistant *can* express the same things in free-form code, but that **leaves the designer wizard** and is harder to maintain — use it **only for special cases** the wizard cannot express (custom expressions, multi-step logic, etc.).

`propertyKey` — optional nested field key inside state/property/App Store object → `parameterValue`.

Form binding (designer FORM): `formLoaderId` = FORM_LOADER element guid, `formElementId` = field guid inside that form. Optional `parameterValue` = JSON array indexes when the field is under a grid/card.

`set_event_operation_input_from_api` also takes **`componentApiId`** (not app-level `apiId`); it resolves `remoteApiId` internally. Discover output params with `get_component_api_service(componentApiId)` → `remoteApiId` → `get_api_parameter_list(remoteApiId, parameterKind="Output")`.

`set_event_operation_input_from_app_store`: resolve GUIDs via `list_app_stores` / `list_app_store_properties` — see `/skills/app-store-public-data/SKILL.md`.

## Nested operations

Both fields are **always required** (never null):

| parent_operation_guid | branch | Meaning |
| --------------------- | ------ | ------- |
| `"Root"` | `"Root"` | Event-level operation |
| `<parent-guid>` | `"OnSuccess"` / `"OnError"` | Nested under parent (API/JS success-error **or** Condition if/else) |

When `branch` is `OnSuccess` / `OnError`, `parent_operation_guid` must be a real GUID — `"Root"` is rejected.

For **Condition** nodes: `OnSuccess` = if, `OnError` = else (see § Condition if/else above).

```text
# Parent API at event root
create_event_operation_call_api(
  event_guid, componentApiId="...", parent_operation_guid="Root", branch="Root"
)  # → parent_guid

# Success / error handlers under that parent
create_event_operation_alert(
  event_guid, parent_operation_guid=parent_guid, branch="OnSuccess", ...
)
create_event_operation_alert(
  event_guid, parent_operation_guid=parent_guid, branch="OnError", ...
)

# List roots vs children
list_event_operations(event_guid, parent_operation_guid="Root", branch="Root")
list_event_operations(event_guid, parent_operation_guid=parent_guid, branch="OnSuccess")
```

## Workflow example — کلیک دکمه → API

```text
# 1. Attach app API to component (if not already)
list_apis(nameSearch="...")                    # → app-level apiId
add_api_to_component(..., apiId="...")         # → componentApiId

# 2. Event + call-api operation
create_element_event(...)
create_event_operation_call_api(
  event_guid, componentApiId="...", parent_operation_guid="Root", branch="Root"
)  # → parent_guid

# 3. Optional success/error children
create_event_operation_alert(
  event_guid, parent_operation_guid=parent_guid, branch="OnSuccess"
)
create_event_operation_alert(
  event_guid, parent_operation_guid=parent_guid, branch="OnError"
)

# 4. Wire inputs
sync_event_operation(operation_guid)
list_event_operation_inputs(operation_guid)
set_event_operation_input_from_state(...)      # per input
```

## Inspect / delete / update

```
list_event_operations(event_guid, parent_operation_guid="Root"|parent_guid, branch="Root"|OnSuccess|OnError)
get_event_operation / delete_event_operation
update_event_operation(operation_guid, component_id, name?, condition_json?, have_condition?)
```

`update_event_operation`: set `condition_json` to add/change conditional execution; `have_condition=false` to clear (non-Condition ops only).
