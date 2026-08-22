---
name: states-and-props
description: Component states and properties via component-server.
---

# States and Properties (component-server)

## States
Read: `list_component_states`, `get_component_state`
Write: `create_component_state`, `update_component_state`, `delete_component_state`

## Properties
Read: `list_component_properties`, `get_component_property`
Write: `create_component_property`, `update_component_property`, `delete_component_property`

## Rules
- Create only when explicitly requested
- Check list tools first to avoid duplicate `englishName`

## Schema field (`schemaJson`)

Pass MCP param **`schemaJson`** as a JSON **string**. Same shape for states and properties.

Item format: `[{"key":"<name>","type":"STRING","value":"<optional default>"}, …]`

`type` values are **UPPERCASE**: `STRING`, `NUMBER`, `BOOLEAN`, `GUID`, …

### When to pass it

| Resource | Type | `schemaJson` means |
|----------|------|--------------------|
| State | `Object` / `Array` | field schema of the value |
| Property | `Object` / `Array` | field schema of the value |
| Property | `Function` | **input parameters** of the function |

Scalars (String, Number, Boolean, Guid) do not need `schemaJson`.

### State — Array

```text
create_component_state(
  componentId=...,
  name="...",
  englishName="...",
  stateType="Array",
  stateValue="[]",
  schemaJson='[{"key":"fdfs","type":"BOOLEAN"}]'
)
```

### State — Object

```text
create_component_state(
  componentId=...,
  name="...",
  englishName="...",
  stateType="Object",
  stateValue='{"dsdf":null,"vvvv":false}',
  schemaJson='[{"key":"dsdf","value":"null","type":"STRING"},{"key":"vvvv","value":"","type":"BOOLEAN"}]'
)
```

### Property — Object / Array / Function

```text
create_component_property(
  componentId=...,
  name="...",
  englishName="...",
  parameterType="Object",   # or Array or Function
  schemaJson='[{"key":"userId","type":"STRING"},{"key":"active","type":"BOOLEAN"}]'
)
```

For `Function`, the same list describes the function’s **inputs** (name + type), not a data object.

To **invoke** a Function property from an event, use
`create_event_operation_call_property` («فراخوانی پارامتر کامپوننت») — see `/skills/component-events/SKILL.md`.

Same `schemaJson` rules apply to `update_component_state` and `update_component_property`.
