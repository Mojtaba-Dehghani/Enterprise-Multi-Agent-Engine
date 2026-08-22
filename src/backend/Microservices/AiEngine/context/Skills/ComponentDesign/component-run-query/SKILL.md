---
name: component-run-query
description: Attach API services or Javascript functions to a component via dedicated component-server tools.
---

# Component Run Queries (component-server)

Load before any run-query / Javascript tool on component-server.

## Two levels

1. **App level** — define backend APIs on **api-server**
   (`create_api`, `import_swagger`, …). See `/skills/api-lifecycle/SKILL.md`.
2. **Component level** — register on the current component with the tools below
   (separate tools for API vs Javascript).

## API on component

| Tool                           | Purpose                               |
| ------------------------------ | ------------------------------------- |
| `list_component_api_services`  | List attached APIs                    |
| `get_component_api_service`    | Get one by guid                       |
| `add_api_to_component`         | Attach app-level API                  |
| `update_component_api_service` | Update metadata                       |
| `remove_api_from_component`    | Remove binding (not app-level delete) |

```
# 1. App level (api-server)
list_apis(nameSearch="...")

# 2. Component level
add_api_to_component(
  componentID="<component-guid>",
  name="نمایش کاربر",
  englishName="getUser",
  apiId="<api-guid>"
)
```

## Javascript function on component

| Tool                                   | Purpose                        |
| -------------------------------------- | ------------------------------ |
| `list_javascript_functions`            | List functions                 |
| `get_javascript_function`              | Get one by guid                |
| `get_java_script_parameter_list`       | List parameters of a function  |
| `get_java_script_parameter`            | Get one parameter by guid      |
| `create_javascript_function`           | Create function + initial code |
| `update_javascript_function`           | Name / description             |
| `update_javascript_function_code`      | Replace source                 |
| `delete_javascript_function`           | Delete function                |
| `create_javascript_function_parameter` | Add parameter                  |
| `update_javascript_function_parameter` | Update parameter               |
| `delete_javascript_function_parameter` | Delete parameter               |

```
create_javascript_function(
  componentID="<component-guid>",
  name="محاسبه",
  englishName="calculate",
  javaScriptCode="function calculate(a, b) { return a + b; }",
)

update_javascript_function_code(guid="...", javaScriptCode="...")

create_javascript_function_parameter(
  javascriptFunctionGuid="<function-guid>",
  name="a",
  englishName="a",
  parameterType="Number"
)
```

Add each parameter with `create_javascript_function_parameter` after creating the function.

Wire services/functions into UI bindings with element/event tools after they exist.

## Use in events

### Call API

`create_event_operation_call_api` takes **`componentApiId` only** (this binding's guid from `add_api_to_component` / `list_component_api_services`).

Do **not** pass app-level `apiId`, `service_id`, or `remote_api_id` — the tool resolves `remoteApiId` from the component binding.

```text
add_api_to_component(componentID, name, englishName, apiId)  # → componentApiId
create_event_operation_call_api(event_guid, componentApiId="...")
sync_event_operation(operation_guid)
```

### Call Javascript function

`create_event_operation_call_javascript` takes **`javascript_function_id`** (guid from `create_javascript_function` / `list_javascript_functions`).

Upstream: `operationType=RunQuery` with `runQueryId` only (no `remoteApiId`).

```text
create_javascript_function(...)  # → javascript_function_id
create_event_operation_call_javascript(event_guid, javascript_function_id="...")
sync_event_operation(operation_guid)
```

See `/skills/component-events/SKILL.md`.

To bind UI **dataSource** to API output (only when registry `dataSource.supported` is true):

```
# componentApiId = guid from list_component_api_services / add_api_to_component
get_component_api_service(componentApiId)  # → remoteApiId
get_api_parameter_list(remoteApiId, parameterKind="Output")  # api-server
connect_element_data_source_to_api(element_guid, componentApiId, apiParameterId)
```

To bind UI **dataList** to API output (only when registry `dataList.supported` is true):

```
get_component_api_service(componentApiId)  # → remoteApiId
get_api_parameter_list(remoteApiId, parameterKind="Output")
connect_element_data_list_to_api(
  element_guid, componentApiId, listParameterId, valueParameterId, labelParameterId
)
```
