---
name: card-building
description: >-
  Builds and edits AppBuilder CARD_ELEMENT list repeaters / mappers. Load whenever
  a task creates, changes, repairs, or binds CARD_ELEMENT, or when the user wants
  a visual card/tile list mapped over a collection (not a table).
---

# Card Building

Load this skill before planning or mutating `CARD_ELEMENT`.

The AppBuilder registry and `get_elementType_data("CARD_ELEMENT", "full")` are the
source of truth for attrs, `dataList`, events, and parent/child rules.

## What CARD_ELEMENT is

`CARD_ELEMENT` is a **list repeater / mapper**. It has **no meaningful visual
chrome of its own** — appearance comes entirely from its **children**, which
define the **per-item template**. At codegen time the list is mapped once per
item:

```text
dataList.map((cardEnglishNameItem, cardEnglishNameIndex) => (
  <KdpaGrid>…children template…</KdpaGrid>
))
```

- **Required:** `dataList` (list of domain objects) via `connect_element_data_list_*`
- **Not supported on CARD_ELEMENT itself:** `dataSource`
- **Children:** any allowed UI (DIV, LAYOUT, TYPOGRAPHY, BUTTON, IMAGE_BOX, …) —
  that subtree is the template repeated for each list item
- Optional static attr: `noOptionsText` when the list is empty

## When to use Card vs Grid

| Need                                         | Use                                      |
| -------------------------------------------- | ---------------------------------------- |
| Visual cards / tiles / rich per-item layout  | `CARD_ELEMENT` (this skill)               |
| Tabular rows, sorting, filters, column grid  | `DATA_GRID_ADVANCE` / `grid-building`      |

Never substitute `CARD_ELEMENT` for a table, or a grid for a card/tile map, unless
the user explicitly asks for that shape.

## Hard rules

Never:

- leave `CARD_ELEMENT` without a bound `dataList` when the list is known
- leave the card with **no meaningful children** (empty template = useless map)
- bind child display values with DATA_GRID `$cell` — that is **grid-only**
- put `dataSource` on `CARD_ELEMENT` itself (`dataSource.supported === false`)
- invent attrs not listed in the registry for `CARD_ELEMENT`

Always:

- bind the collection on **`CARD_ELEMENT.dataList`**, never through fake attrs
- design the **full per-item template** under the card (structure first, then bind)
- bind each child that shows/uses the current item to the **same list source** as
  the card’s `dataList` (same state / API / parameter / constant source). Codegen
  then resolves fields as `{cardEnglishName}Item?.field` and the index as
  `{cardEnglishName}Index`
- load `/skills/element-registry/SKILL.md` for `connect_element_data_list_*` /
  `connect_element_data_source_*` / dynamic-attr workflows

## Hard invariant: template is never empty

`CARD_ELEMENT` is only a mapper. **At least one direct or nested child** must
define what each mapped item looks like (for example `DIV` → `TYPOGRAPHY` +
`BUTTON`). Planning or finishing with `CARD_ELEMENT(children: [])` is incomplete.

## Example tree

```text
CARD_ELEMENT (dataList → products / users / …)
└─ DIV                          (card chrome / layout)
   ├─ TYPOGRAPHY                (bind field: name — same list source as card)
   ├─ TYPOGRAPHY                (bind field: price)
   └─ BUTTON                    (OnClick acts on current item)
```

Simpler read-only tile:

```text
CARD_ELEMENT
└─ TYPOGRAPHY                   (bind one display field from the item)
```

## Creation strategy

Plan the complete target tree and run
`validate_element_tree_plan(tree, check_attributes=true)` before mutation.

Prefer:

1. `create_nested_elements(CARD_ELEMENT, [template root, …])` so the mapper and
   its template exist together
2. Bind `CARD_ELEMENT` with `connect_element_data_list_*` (state, constant, API, …)
3. For each value-rendering child, bind with the general registry workflow
   (`connect_element_data_source_*` / dynamic attrs) to the **same list source**
   as the card — do not invent `$cell` paths
4. Set `noOptionsText` via create/update attrs when an empty-list message is needed
5. Re-sync the component graph and verify the card has children + a bound list

## Binding checklist

1. `get_elementType_data("CARD_ELEMENT", "full")` and for each child type
2. Card list: `connect_element_data_list_*` on the `CARD_ELEMENT`
3. Child values: `connect_element_data_source_*` (or dynamic attrs) on children,
   matching the card’s list source so codegen uses `{englishName}Item`
4. Events under the card (e.g. BUTTON `OnClick`): plan with
   `/skills/component-events/SKILL.md`; item context uses card index / item,
   not grid `$cell`
5. Apply the global final-result verification plus the acceptance criteria below

## Card vs Grid (binding model)

| | **CARD_ELEMENT** | **DATA_GRID / DATA_GRID_ADVANCE** |
|--|-----------------|--------------------------------|
| Role | Map children template over a list | Table with columns / cells |
| List binding | `dataList` on CARD_ELEMENT | `dataList` on the grid |
| Current item in codegen | `{englishName}Item` | `$cell` (family-specific) |
| Index | `{englishName}Index` | `$cell` index / rowIndex |
| Skill | `/skills/card-building/SKILL.md` | `/skills/grid-building/SKILL.md` |

## Card acceptance criteria for final verification

Must pass all of:

1. Target section uses `CARD_ELEMENT` (not a grid) when the user asked for cards/tiles/map
2. `dataList` is bound on the card when a collection was required
3. The card has at least one meaningful child in the template
4. Display/action children that need the current item are bound to the **same**
   list source as the card (no `$cell` under the card)
5. Report only what the tree actually contains — do not claim a filled template
   when `children` is empty

If any check fails, fix the tree first; do not mark the card task done.
