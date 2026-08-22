---
name: create-elements
description: When to use create_element vs create_nested_elements for element-server tree builds.
---

# create-elements

When to use `create_nested_elements` vs `create_element`.

Load this skill before large builds. For Component Design, `form-building` + `layout-grid` are always-on — load them every session before creates.

## Rule

- **`create_element`** — exactly **one** new node under an **existing** parent.
- **`create_nested_elements`** — **one new parent + all its direct children** in a **single** tool call.

If the plan has a **new** container and several children to create together, always prefer `create_nested_elements`.

## Semantics (critical)

`create_nested_elements(element_input, children)` always creates a **new** parent from `element_input`.
Children attach to that **new** parent. Child objects are **`NestedChildElementInput`** — they must **not** include `parentElementId` at all (only `elementType` + optional attrs/style/validation).

| Intent | Correct tool |
|--------|----------------|
| New LAYOUT + two LAYOUT_ROW nodes | `create_nested_elements(LAYOUT, [LAYOUT_ROW, LAYOUT_ROW])` |
| Five STEPER_ELEMENT nodes under **existing** STEPER_CONTAINER | Five× `create_element(STEPER_ELEMENT, parent=container)` |
| FORM_LOADER + LAYOUT (custom form tree) | **`create_nested_elements(FORM_LOADER, [LAYOUT, …])`** — preferred; skips organTemplate |
| Bare FORM_LOADER only | Avoid — organTemplate injects `LAYOUT_ROW` → `LAYOUT_CELL` under FORM_LOADER (**without** `LAYOUT`) |

### Preferred for new parent + children

```
create_nested_elements(
  element_input={ elementType: "LAYOUT", parentElementId: "<existing-parent-guid>", ... },
  children=[
    { elementType: "BUTTON", attrs: {...} },
    { elementType: "BUTTON", attrs: {...} },
  ]
)
```

**Do not** put `parentElementId` on any child. Only `element_input.parentElementId` (the existing attachment point) is set.

### FORM_LOADER organ (if bare `create_element` was used)

`create_element(FORM_LOADER)` expands organTemplate → `FORM_LOADER` → `LAYOUT_ROW` → `LAYOUT_CELL` and returns `organ: true` + `created.children`.

**Do not** leave that organ row empty and build a parallel `LAYOUT` beside it.

Preferred recovery:

1. Create `LAYOUT` under the FORM_LOADER.
2. `move_element` the organ `LAYOUT_ROW` under that `LAYOUT`.
3. Put fields into the organ `LAYOUT_CELL` (and add more rows/cells as needed).

Better: avoid organ entirely with `create_nested_elements(FORM_LOADER, [LAYOUT, …])`.

### GRID_CONTAINER / DATA_GRID_ADVANCE organs

For tables/grids, load `/skills/grid-building/SKILL.md` first.

- Bare `create_element(GRID_CONTAINER)` expands the **standard** organ (`Header + DATA_GRID`) — wrong when the target is `DATA_GRID_ADVANCE`.
- Bare `create_element(DATA_GRID_ADVANCE)` expands a designer organ whose **root is already a `GRID_CONTAINER`** — do not nest that under another `GRID_CONTAINER`.
- Prefer an explicit custom scaffold via `create_nested_elements(GRID_CONTAINER, [GRID_CONTAINER_HEADER, DATA_GRID|DATA_GRID_ADVANCE])`.
- **Fixed columns are atomic:** for each column under the returned grid guid, use
  one `create_nested_elements(DATA_GRID_ADVANCE_COLUMN|DATA_GRID_COLUMN, [TYPOGRAPHY|…])`.
  Do **not** `create_element(column)` alone and add the cell child in a second call
  — that leaves empty columns and doubles create traffic.

### CARD_ELEMENT

For card/tile list repeaters, load `/skills/card-building/SKILL.md` first.
Prefer `create_nested_elements(CARD_ELEMENT, [template…])` so the mapper and
per-item template exist together; then bind `dataList` and child fields to the
same list source.

### Wrong (nests steps under each other)

```
create_nested_elements(
  element_input={ elementType: "STEPER_ELEMENT", parentElementId: steperContainerGuid },
  children=[{ elementType: "STEPER_ELEMENT", ... }, ...]
)
```

### Wrong — parentElementId on children

```
create_nested_elements(
  element_input={ elementType: "LAYOUT", parentElementId: formLoaderGuid },
  children=[
    { elementType: "LAYOUT_ROW", parentElementId: "…" },  // NEVER — omit parentElementId
  ]
)
```

## Anti-pattern (slow) — new parent with many children via create_element chain

```
create_element(LAYOUT) → guid A
create_element(BUTTON, parent=A) → guid B
create_element(BUTTON, parent=A) → guid C
```

Prefer one `create_nested_elements` instead.

## Depth

Each call creates **one level** (parent + direct children only).

For `LAYOUT → LAYOUT_ROW → [TEXT_BOX, TEXT_BOX]`:

1. `create_nested_elements(LAYOUT_ROW, [TEXT_BOX, TEXT_BOX])` under existing LAYOUT, **or**
2. `create_nested_elements(LAYOUT, [LAYOUT_ROW])` then `create_nested_elements(LAYOUT_ROW, [TEXT_BOX, TEXT_BOX])` if LAYOUT is new too.

Work **bottom-up** when intermediate parents are also new.

## Hard gates

Create/paste/move reject:

- Illegal `childrenElementTypes` / `parentElementTypes`
- FORM fields outside a FORM_LOADER ancestor
- e.g. `LAYOUT_ROW` under non-`LAYOUT`, `STEPER_ELEMENT` under `STEPER_ELEMENT`

Fix the Tree JSON; do not retry the same illegal call.

## Tree JSON → todos

Group siblings under the same **new** parent into **one** executor task / one `create_nested_elements` call.
Executor briefs for forms **must** paste the validated Tree JSON.

## After create

`create_nested_elements` re-fetches the result and returns a `created` object:

```
{ "success": true,
  "data": <upstream status>,
  "created": {
    "parent":   { "guid": "...", "controlType": "...", "name": "..." },
    "children": [ { "guid": "...", "controlType": "...", "name": "..." }, ... ]
  } }
```

- Take child guids from `created.children[*].guid` (multiple elements are usually created at once — never assume only the parent exists, and never guess guids).
- Use these guids for later `update_element_attrs` / `update_element_style` / `update_element_validation`, events, or bindings — do not recreate.
- The component graph cache is auto-invalidated server-side; call `sync_component_graph` / `get_component_tree_overview` again to see the refreshed tree.
