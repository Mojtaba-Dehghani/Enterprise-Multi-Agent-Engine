---
name: element-tree-ops
description: Copy/paste and cut/move element subtrees on element-server.
---

# Element tree copy & move (element-server)

Matches designer tree context menu: **Copy / Cut / Paste**.

## Copy → Paste (duplicate)

Use **`paste_element`** — source stays; a **new** subtree is created.

```
paste_element(
  source_element_id="<guid-to-copy>",
  parent_element_id="<target-parent-guid>",
  component_id="<component-guid>",
  order_in_parent=1
)
```

Returns `guid` of the **new** root element — use it for follow-up bindings/events.

## Cut → Paste (reparent / move)

Use **`move_element`** — same element GUID, new parent (no duplicate).

```
move_element(
  element_id="<guid-to-move>",
  new_parent_id="<target-parent-guid>",
  order_in_parent=1
)
```

## When to use which

| User intent | Tool | Source after |
| ----------- | ---- | ------------ |
| کپی المان | `paste_element` | Original + new copy |
| جابجایی / برش | `move_element` | Same GUID, new parent |
| ساخت از صفر | `create_element` / `create_nested_elements` | New GUID |

**LAYOUT note:** `move_element` is the right tool for placing existing form fields into `LAYOUT_CELL` targets **after** the grid scaffold (`LAYOUT` → `LAYOUT_ROW` → `LAYOUT_CELL`) exists. It does not replace building a valid scaffold — see `/skills/layout-grid/SKILL.md` § *Fixing layout*.

## Validation (mandatory)

Before paste or move:

1. `get_element_data(source)` / `get_element_data(element_id)` → child `elementType`
2. `get_element_data(parent)` → parent `elementType`
3. `can_place_element(parent_type, child_type)` on **knowledge-server**

Do not paste/move into an invalid parent or into a descendant of the moved node.

## Workflow example

```text
# Duplicate a BUTTON under another LAYOUT_CELL
paste_element(source_element_id, parent_element_id, component_id)
# → use returned guid for events/bindings

# Move a TEXT_BOX to another row
move_element(element_id, new_parent_id)
```

After either call the component graph cache is invalidated — `sync_component_graph(component_id)` to read the fresh tree.
