---
name: api-lifecycle
description: >-
  Create, update, delete, list backend API services and operation
  groups, and import services in bulk from an OpenAPI 3 (Swagger) document.
---

# API Lifecycle

Load before `create_api`, `update_api`, `delete_api`, `import_swagger`, or any `*_operation_group` tool.

## MCP server

**api-server**

## Create one service

```
create_api(
  name="کاربران",
  englishName="GetUser",
  apiPath="/users/{id}",      # or "/users/:id"
  apiMethodKind="GET",
  description="دریافت یک کاربر",
  baseUrl="https://api.example.com",
  authenticationType="TOKEN_AUTHENTICATION",
  queryParams=["page", "pageSize"],
  bodyParams={"name": "string", "age": "integer"}
)
```

- `apiPath` accepts `{id}` or `:id`; path params are derived automatically — **don't** list them yourself.
- `baseUrl` is a plain URL string; the tool wraps it into the domain descriptor.
- Provide **either** `baseUrl` **or** `operationGroupId`. With an operation group, `authenticationType` is forced to `NO_AUTHENICATION`.
- `queryParams` = list of names (URL-bound). `bodyParams` = `{name: type}` with type `string`/`integer`/`boolean` (body-bound).
- `authenticationType`: `NO_AUTHENICATION` | `TOKEN_AUTHENTICATION` | `BASIC_AUTHENTICATION`.

**Capture the returned service `guid`.**

## Operation groups (shared base URL + auth)

```
list_operation_groups(name?, page?, pageSize?)

create_operation_group(
  name="سرویس‌های فروشگاه",
  englishName="Shop",
  baseUrl="https://api.shop.com",
  authenticationType="TOKEN_AUTHENTICATION"
  # or env-based: envKeyName="SHOP_BASE_URL"
)

update_operation_group(guid, name, englishName, baseUrl, authenticationType?)  # send full desired state
delete_operation_group(guid)
```

- The tool builds the base-URL descriptor and the generated axios `code` for you.
- To put many services under one host: create the group, then pass its `guid` as `operationGroupId` to `create_api` / `import_swagger`.

## Import from Swagger (batch)

Requires an **uploaded** OpenAPI 3 file (`sessionId`). Never paste or regenerate
the OpenAPI JSON in the tool call.

```
import_swagger(
  sessionId="<upload session id from the prompt>",
  baseUrl="https://api.example.com",
  include=["GET /users", "/orders"]   # optional subset; omit to import all
)
```

- **`sessionId` is required** — the tool loads the original file from upload-server. Pass it **exactly** as in the prompt (including a leading `$` when present — that character is part of the id; do not strip it).
- Use `read_uploaded_file(sessionId)` first only to summarize endpoints for the user / choose an `include` filter — then call `import_swagger(sessionId=…)`.
- `include` filters by `"METHOD path"` or bare `path`; omit to import every operation. Use this when the file has many endpoints but the user wants only some.
- Only **OpenAPI 3 (JSON)** is supported (Swagger 2 is rejected).
- Use `operationGroupId` instead of `baseUrl` to attach all to a group.

## Update

```
update_api(
  guid="<service-guid>",
  name="نام جدید",
  apiPath="/users/{id}/profile",
  apiMethodKind="POST"
)
```

## Delete

```
delete_api(guid="<service-guid>")
```

Confirm the guid with `get_api` first — deletion is irreversible and may
break pages/components that call the service.

## Read

- `list_apis(name?, englishName?, nameSearch?, page?, pageSize?)`
- `get_api(guid)`
- `get_api_parameter_list(apiId, parameterKind?, parameterBindingKind?, parentParameterGuid?)`
- `get_api_parameter(guid)` — one parameter by guid

### Parameter kinds

| `parameterKind` | Meaning |
|-----------------|---------|
| `Input` | Request parameter — **requires** `parameterBindingKind` on create |
| `Output` | Response field — no binding kind |

| `parameterBindingKind` (Input only) | Where it is sent |
|-------------------------------------|------------------|
| `Header` | HTTP header |
| `Url` | Path or query segment |
| `Body` | Request body |
| `Dynamic` | Dynamic URL segment |
| `Authentication` | Auth credential slot |

## API parameters (CRUD)

```
# List response fields (default)
get_api_parameter_list(apiId, parameterKind="Output")

# List body inputs
get_api_parameter_list(apiId, parameterKind="Input", parameterBindingKind="Body")

# Simple header param
create_api_parameter(
  apiId="<api-guid>",
  name="توکن",
  englishName="Authorization",
  parameterKind="Input",
  parameterBindingKind="Header",
)

# Nested output object field
create_api_parameter(
  apiId="<api-guid>",
  name="شناسه",
  englishName="id",
  parameterKind="Output",
  parentParameterGuid="<parent-output-param-guid>",
  outputKind="StandardType",
  standardType="String",
)

update_api_parameter(guid, apiId, name="...", description="...")
delete_api_parameter(guid, apiId?)
```

## Use inside a component

APIs defined here are **app-level**. To call one from a component UI or
events, the component-design agent must register it on **component-server**:

```
add_api_to_component(
  componentID="<component-guid>",
  name="...",
  englishName="...",
  apiId="<api-guid>"
)
```

See `/skills/component-run-query/SKILL.md` on component-server.
