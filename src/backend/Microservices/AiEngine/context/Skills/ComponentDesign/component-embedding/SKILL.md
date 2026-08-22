---
name: component-embedding
description: Embed one reusable component inside another via PLACE_HOLDER + customComponentID.
---

# Component embedding (element-server)

Use when a page/layout/component should **render another component** inside its tree.

## Tool

**`embed_component(parent_element_id, embedded_component_id, order_in_parent=1)`**

Creates a `PLACE_HOLDER` with:

| Field | Value |
| ----- | ----- |
| `controlType` | `PLACE_HOLDER` |
| `elementType` | `CUSTOM` |
| `customComponentID` | GUID of the component to embed |
| `elementText` | KDL with `elementType` = embedded component `englishName`, local `./{englishName}.jsx` dependency |

Do **not** use generic `create_element` for this — it cannot set `customComponentID` or `elementType=CUSTOM`.

## Resolve embedded component GUID

On **component-catalog-server**:

```
list_components(searchText="...")
resolve_component(resourceType="NORMAL", resourceGuid="<component-guid>")
```

Use `data.guid` as `embedded_component_id`.

## Workflow

```text
# 1. Find component to embed
list_components / resolve_component

# 2. Validate parent accepts PLACE_HOLDER (when possible)
can_place_element(parent_element_type, "PLACE_HOLDER")

# 3. Embed
embed_component(parent_element_id, embedded_component_id)

# 4. Optional — wire embedded component input properties
list_component_properties(embedded_component_id)
# PLACE_HOLDER create auto-adds related binding rows; connect values via
# connect_element_dynamic_attr_* on the new element guid if needed
```

## Copy vs create

| Goal | Tool |
| ---- | ---- |
| Embed existing reusable component | `embed_component` |
| Duplicate element subtree in same component | `paste_element` |
| New built-in control (BUTTON, TEXT_BOX, …) | `create_element` / `create_nested_elements` |

After embed: `sync_component_graph(owner_component_id)` to refresh the instance KG.
