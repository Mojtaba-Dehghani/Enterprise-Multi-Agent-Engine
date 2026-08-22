---
name: app-store-public-data
description: >-
  Create and manage AppBuilder Public Data (App Store / داده عمومی): stores,
  properties, and methods; bind elements and conditions; call methods from
  events. Load when the user mentions App Store, Public Data, or داده عمومی.
---

# App Store — Public Data (داده عمومی)

App Store is **app-level shared state**, not an app marketplace. UI label:
**داده عمومی** / Public Data.

## When to load

Load this skill before creating/editing Public Data, binding elements to it,
using it in advanced conditions, or calling store methods from events.

## Model

```
AppStore (store)
  ├── Properties  — typed values (String/Number/Boolean/Array/Object)
  └── Methods     — Zustand-like mutators
```

Upstream field typos (keep as-is): `presist`, `propretyType`.

## MCP server

**app-store-server** (`/app-store/mcp`)

| Action | Tool |
| ------ | ---- |
| List / get store | `list_app_stores`, `get_app_store` |
| Create / update / delete store | `create_app_store`, `update_app_store`, `delete_app_store` |
| Properties | `list/get/create/update/delete_app_store_property` |
| Methods | `list/get/create/update/delete_app_store_method` |

### Who can write (HARD)

| Role | Access |
| ---- | ------ |
| Orchestrator (`component_design_ui`) | **READ-only** (`list_*` / `get_*`) |
| Executor (`component_design_element`) | **READ + WRITE** (`create_app_store`, property/method CRUD, …) |

Orchestrator must **`task` → `componentExecutor`** for creates/updates/deletes.
**Never refuse** create because your own tools are read-only.
**Never** tell the user Public Data create requires an App-level assistant — it is in scope for Component Design via the executor.

### Create store

```
create_app_store(name="سبد خرید", englishName="Cart", persist=1)
```

- `persist=1` → keep values in the browser (`presist` upstream)
- Capture returned store `guid`

### Create property (+ optional setter)

```
create_app_store_property(
  appStoreId="<store-guid>",
  name="تعداد",
  englishName="count",
  propretyType="Number",
  value="0",
  createMethod=True,
)
```

### Create method

Code shape (Zustand-like):

```js
(value) => { set(state => ({ ...state, count: value })) }
```

```
create_app_store_method(
  appStoreId="<store-guid>",
  name="تنظیم تعداد",
  englishName="setCount",
  code="(value) => { set(state => ({ ...state, count: value })) }",
  parameterCount=1,
)
```

## Consume — value bindings

Resolve `appStoreId` / `appStorePropertyId` via list tools first.

| Surface | Tool | Upstream |
| ------- | ---- | -------- |
| dataSource | `connect_element_data_source_to_app_store` | `setValueModel=AppStore` |
| dataList | `connect_element_data_list_to_app_store` | `listValueModel=APP_STORE` |
| dynamic_attrs | `connect_element_dynamic_attr_to_app_store` | `parameterType=AppStore` |
| Condition operand | `create_condition_field_from_app_store` | `conditionValueModel=AppStore` |
| Event operation input | `set_event_operation_input_from_app_store` | `parameterType=AppStore` |

Prefer these wizard tools over Program Assistant when the value lives in Public Data.

## Mutate from events

```
create_event_operation_app_store(
  event_guid,
  app_store_id="<store-guid>",
  method_id="<method-guid>",
  parent_operation_guid="Root",
)
sync_event_operation(operation_guid)
list_event_operation_inputs(operation_guid)
# → set_event_operation_input_from_* / _from_app_store for each param
```

See `/skills/component-events/SKILL.md`.

## vs component state

| | App Store (Public Data) | Component state |
| - | ----------------------- | --------------- |
| Scope | App-wide | Single component |
| CRUD server | app-store-server | component-server |
| Mutate op | `create_event_operation_app_store` | `create_event_operation_set_state` |

Use Public Data when multiple components/pages share the same values; use
component state for local UI state.

## Acceptance checklist

- [ ] Store created with valid `englishName`
- [ ] Properties/methods created under that store
- [ ] Bindings use App Store tools (not Formula) when reading Public Data
- [ ] Event method calls resolve store + method GUIDs before create
- [ ] Orchestrator only lists/gets; executor performs writes
