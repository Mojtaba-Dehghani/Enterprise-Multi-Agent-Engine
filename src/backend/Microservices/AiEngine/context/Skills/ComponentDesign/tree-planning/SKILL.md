---
name: tree-planning
description: Plan registry-validated Tree JSON for UI components. Use before any structural UI change.
---

# Tree Planning

## Mandatory Protocol
1. For each element type → `get_elementType_data(type, "static_attrs")`
2. Before nesting → `get_elementType_data(parent, "childrenElementTypes")`
3. If defined → `get_elementType_data(child, "parentElementTypes")`
4. If `selfClosing=true` → `children=[]`
5. If element events are needed → `get_elementType_data(type, "events")` and only plan kinds listed in `events.kinds` when `events.supported` is true

Never assume types, attrs, hierarchy, or event kinds.

## Structural Rules
- Types must exist in the registry
- Include all required `static_attrs`
- `attrs` ⊆ `static_attrs` ∪ `dynamic_attrs`
- Respect `childrenElementTypes` and `parentElementTypes`

## Strict Output Contract
Valid JSON only. No comments.

```json
{
  "meta": {
    "isForm": false,
    "isMultiStep": false,
    "usesLayout": false,
    "rootType": "string"
  },
  "tree": {
    "type": "elementType",
    "attrs": {},
    "style": {
      "general": {},
      "responsive": { "xs": {}, "sm": {}, "md": {}, "lg": {}, "xl": {} },
      "hover": {}
    },
    "children": []
  }
}
```

Every node: `type`, `attrs`, `style`, `children`. No null. No extra keys.
`meta.rootType` must equal `tree.type`.

## Read-Only Tools
**element-server:** `get_elements`, `get_element_data`, `get_all_elements_data`, `get_elementType_data`, `paste_element`, `move_element`

**component-server:** `resolve_component`, `list_component_states`, `get_component_state`, `list_component_properties`, `get_component_property`

**event-server:** events + operations — `create_event_operation_set_state`, `create_event_operation_call_api`, `create_event_operation_alert`, … (one tool per operation kind; see component-events skill)

**component-catalog-server:** `list_components`, `resolve_component` — resolve `embedded_component_id` before `embed_component`
