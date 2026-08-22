---
name: grid-building
description: >-
  Builds and edits AppBuilder GRID_CONTAINER, DATA_GRID, DATA_GRID_ADVANCE, grid
  columns, grouped columns, headers, panels, and row bindings. Load whenever a
  task creates, changes, repairs, or binds any grid/table element.
---

# Grid Building

Load this skill before planning or mutating any of these element families:

- `GRID_CONTAINER`, `GRID_CONTAINER_HEADER`, `GRID_*_PANEL`, `GRID_*_BUTTON`
- `DATA_GRID`, `DATA_GRID_COLUMN`
- `DATA_GRID_ADVANCE`, `DATA_GRID_ADVANCE_COLUMN`,
  `DATA_GRID_ADVANCE_GROUP_COLUMN`

The AppBuilder registry and `get_elementType_data(type, "full")` are the source
of truth. The package documentation is conceptual reference only; never copy a
React prop into AppBuilder unless that attr exists in the registry:

- Standard grid: React Data Table Component v7 — https://v7.reactdatatable.com/
- Advanced grid: AG Grid React — https://www.ag-grid.com/react-data-grid/getting-started/

## Hard hierarchy

Every grid screen starts with one `GRID_CONTAINER`.

```text
GRID_CONTAINER
├─ GRID_CONTAINER_HEADER       optional, shared by both grid types
├─ exactly one grid:
│  ├─ DATA_GRID               standard
│  └─ DATA_GRID_ADVANCE        advanced
├─ PAGINATION                optional external paging for server mode
├─ GRID_ADD_PANEL / GRID_EDIT_PANEL / GRID_SEARCH_PANEL / GRID_VIEW_PANEL
├─ GRID_CUSTOM_PANEL / GRID_ADD_EDIT_PANEL
└─ GRID_EDIT_BUTTON / GRID_DELETE_BUTTON / GRID_VIEW_BUTTON / GRID_ARCHIVE_BUTTON
```

Header, external pagination, panels, and container-level action buttons are
direct `GRID_CONTAINER` children. They are not children of either grid and do
not determine which grid type is used.

Never:

- place `DATA_GRID` or `DATA_GRID_ADVANCE` outside `GRID_CONTAINER`
- put both grid types in one `GRID_CONTAINER`
- put columns directly under `GRID_CONTAINER`
- put shared headers/panels/buttons inside a grid
- mix standard and advanced column types
- enable built-in `DATA_GRID_ADVANCE.pagination` when `dataType=server`
- create or leave a fixed grid column without at least one cell child element
- create a fixed column with bare `create_element` and add its cell child later
  — use one `create_nested_elements(column, [TYPOGRAPHY|…])` per column instead

## Hard invariant: fixed columns are never empty

`DATA_GRID_COLUMN` and `DATA_GRID_ADVANCE_COLUMN` are column wrappers/configuration,
not visible cell content by themselves. **Every fixed column must contain at
least one direct child element.** Setting only `field`, `label`, `fieldType`,
filtering, width, or sorting is incomplete and produces an empty column.

- For read-only text/date/number values, create a `TYPOGRAPHY` child by default.
- For editable values, create an appropriate editor such as `TEXT_BOX`,
  `DATE_PANEL`, `DROP_DOWN_LIST`, `CHECK_BOX`, or another registry-approved child.
- A column may contain a combination of renderer/editor/action elements when
  required (for example `TYPOGRAPHY` plus `GRID_EDIT_BUTTON`).
- Bind each value-rendering child to the current-row field after create using
  the general `dataSource` workflow in `/skills/element-registry/SKILL.md`.
- This invariant applies to fixed `DATA_GRID_COLUMN` and
  `DATA_GRID_ADVANCE_COLUMN`; it does not require adding children to dynamic-column
  types whose columns are generated from metadata.

Never plan, delegate, create, or finish a Tree JSON containing:

```text
DATA_GRID_COLUMN(children missing or [])
DATA_GRID_ADVANCE_COLUMN(children missing or [])
```

Before mutation, each fixed column in the planned Tree JSON must already show
its concrete child element(s). After mutation, sync the component graph and
repair any fixed column whose child list is empty. Do not treat column attrs
(`field`, `label`, `fieldType`, …) as a substitute for cell children.

## Choose the grid

**Default to `DATA_GRID_ADVANCE`.** It is the preferred grid for virtually every
table, including ordinary lists, because it supports server mode, grouped
headers, pinning, rich filters, inline editing, top/bottom rows, and large
datasets.

Use the standard `DATA_GRID` **only when the user explicitly asks for a simple
grid** (for example "گرید ساده" / "simple table"). Do not pick `DATA_GRID` on
your own just because a table looks ordinary.

| Situation                                       | Use                         |
| ----------------------------------------------- | --------------------------- |
| Any table, unless the user says otherwise       | `DATA_GRID_ADVANCE` (default) |
| User explicitly requests a simple/standard grid | `DATA_GRID`                  |

## Standard DATA_GRID

Valid fixed-column path:

```text
GRID_CONTAINER → DATA_GRID → DATA_GRID_COLUMN
                           └─ TYPOGRAPHY | TEXT_BOX | BUTTON | CHECK_BOX
```

Example, one `name` column:

```text
GRID_CONTAINER
└─ DATA_GRID
   └─ DATA_GRID_COLUMN (label: Name)
      └─ TYPOGRAPHY (row field: name)
```

- Add fixed columns as direct `DATA_GRID_COLUMN` children.
- Put one or more cell renderer/editor elements inside every fixed column;
  creating only the `DATA_GRID_COLUMN` is never sufficient.
- Use `connect_element_dynamic_attr_to_constant` for a fixed column `label`
  because `label` is a registry `dynamic_attr`, not a static create attr.
- Bind the row array on `DATA_GRID.dataList`, never through `attrs.data`.
- Bind child cell values from the relevant row field. The code generator
  recognizes descendants of a grid column and resolves API/state fields against
  the current row (`$cell`).

## Advanced DATA_GRID

Valid paths:

```text
GRID_CONTAINER → DATA_GRID_ADVANCE → DATA_GRID_ADVANCE_COLUMN
                                   └─ TYPOGRAPHY | TEXT_BOX | BUTTON | CHECK_BOX

GRID_CONTAINER → DATA_GRID_ADVANCE → DATA_GRID_ADVANCE_GROUP_COLUMN
                                   ├─ DATA_GRID_ADVANCE_COLUMN
                                   └─ DATA_GRID_ADVANCE_GROUP_COLUMN
                                      └─ DATA_GRID_ADVANCE_COLUMN
```

Example, grouped user information:

```text
GRID_CONTAINER
└─ DATA_GRID_ADVANCE
   └─ DATA_GRID_ADVANCE_GROUP_COLUMN (label: User information)
      ├─ DATA_GRID_ADVANCE_COLUMN (field: name, label: Name)
      │  └─ TYPOGRAPHY
      ├─ DATA_GRID_ADVANCE_COLUMN (field: email, label: Email)
      │  └─ TYPOGRAPHY
      └─ DATA_GRID_ADVANCE_COLUMN (field: status, label: Status)
         └─ TYPOGRAPHY
```

- A group organizes columns and holds no row value itself.
- Groups may recursively contain advanced groups, fixed columns, or dynamic
  advanced columns.
- Set each ordinary advanced column `field` to the matching row-object key.
- Put one or more cell renderer/editor elements inside every
  `DATA_GRID_ADVANCE_COLUMN`; the column must never remain empty.
- Bind the row array on `DATA_GRID_ADVANCE.dataList`, never through
  `attrs.rowData`.
- Set advanced-only attrs (`dataType`, pinning, filtering, editing, summaries,
  etc.) only when present in that element's registry entry.

## Advanced grid data mode and pagination

Choose `DATA_GRID_ADVANCE.dataType` deliberately:

### `server` mode (preferred)

- Prefer this mode for normal AppBuilder API-backed grids, large datasets, and
  any request where paging/filtering/sorting belongs to the backend.
- Bind only the current server result slice to `DATA_GRID_ADVANCE.dataList`.
  The API/service inputs must represent the active page, page size, filters,
  and sorting; do not fetch the complete dataset merely to display one page.
- Set `dataType: "server"` and **always** set `pagination: false`.
- If paging is required, create one self-closing `PAGINATION` as a direct
  sibling of `DATA_GRID_ADVANCE` under the same `GRID_CONTAINER`.
- After the grid exists, set `PAGINATION.paginationElement` to the target
  grid's exact `englishName`. This link is required; do not bind a separate
  `dataList` to `PAGINATION`.
- Configure server page-size choices with `PAGINATION.pageTotalCount`, for
  example `[{"value":"10","label":"10"},{"value":"20","label":"20"}]`.
  `paginationPageSize` and `paginationPageSizeSelector` belong to client mode.
- Bind `PAGINATION.totalCount` or `pageCount` when the generated service/API
  integration does not supply the required count automatically.

```text
GRID_CONTAINER
├─ DATA_GRID_ADVANCE (dataType: server, pagination: false)
│  └─ advanced columns...
└─ PAGINATION (paginationElement: <DATA_GRID_ADVANCE englishName>)
```

### `client` mode

- Use only when the full row dataset is loaded up front and should be managed
  in the browser.
- AG Grid performs filtering, sorting, and paging locally.
- Built-in `pagination` may be true. Configure it with
  `paginationPageSize` and `paginationPageSizeSelector`.
- Do not add a sibling `PAGINATION` for the same client-side paging flow.

## Creation strategy and organ templates

Plan the complete target tree and run
`validate_element_tree_plan(tree, check_attributes=true)` before mutation.

Prefer a deterministic custom scaffold:

1. `create_nested_elements(GRID_CONTAINER, [GRID_CONTAINER_HEADER, selected grid])`
2. Use the returned grid GUID.
3. **For every fixed column**, create column + cell child **atomically** in one
   call — never `create_element(column)` then a later `create_element(TYPOGRAPHY)`:
   ```
   create_nested_elements(
     element_input={
       elementType: "DATA_GRID_ADVANCE_COLUMN",  // or DATA_GRID_COLUMN
       parentElementId: <gridGuid>,
       attrs: { field, width, ... }           // label via dynamic-attr after
     },
   children=[{ elementType: "TYPOGRAPHY" }]
   )
   ```
   Then bind the child to the row field using the general registry workflow.
4. Do not move on to binding or completion while any fixed column is empty.
5. For server paging, create and link the sibling `PAGINATION` only after the
   grid's `englishName` is known.
6. Bind grid `dataList`, labels, and cell values only after the structure exists.
7. Re-sync and verify that the container has exactly one grid, the column count
   matches the plan, and every fixed column has at least one child.

Organ caveats:

- Bare `create_element(GRID_CONTAINER)` expands the standard organ template and
  automatically creates `GRID_CONTAINER_HEADER + DATA_GRID` (the standard grid).
  Because `DATA_GRID_ADVANCE` is the default choice, do **not** rely on this bare
  expansion for a normal grid — it produces the simple grid.
- Only use the standard organ when the user explicitly asked for a simple grid.
- `DATA_GRID_ADVANCE` also has a designer organ whose root is a `GRID_CONTAINER`;
  do not create it under an already-created `GRID_CONTAINER`. Prefer the explicit
  custom scaffold above and pass `DATA_GRID_ADVANCE` as the selected grid.

For existing grids, sync the component graph first. Reuse the current
`GRID_CONTAINER`; do not add another wrapper merely to add columns, a header, or
a panel.

## Panels, action buttons, and advanced cell modes

- Panels (`GRID_ADD_PANEL`, `GRID_EDIT_PANEL`, …) and `GRID_*_BUTTON` are **siblings** of
  the grid under `GRID_CONTAINER`, not column children.
- FORM fields inside a panel still need an explicit nested `FORM_LOADER`
  (`panel → FORM_LOADER → LAYOUT → …`). A panel is **not** a FORM_LOADER ancestor.
- Do not place both standalone Add/Edit panels and a `GRID_ADD_EDIT_PANEL` wrapper
  for the same workflow — they are mutually exclusive in the designer.
- Edit/View action buttons live in **static column cells** and need a `panelId`
  pointing at the sibling panel.
- On `DATA_GRID_ADVANCE_COLUMN` cell children, `showMode` selects role:
  - default / omit → cell renderer
  - `edit` → cell editor
  - `top-row` → pinned-top renderer
- Generated row access differs by grid family (do not invent the expression;
  bind through registry tools): simple uses `$cell?.[0]…`, advanced uses
  `$cell?.[0]?.data…`.

## Binding checklist

1. Query `get_elementType_data(..., "full")` for the container, selected grid,
   every column type, and each cell child.
2. Grid rows: `connect_element_data_list_*` on the grid.
3. Fixed labels: dynamic-attr binding on the column/group.
4. Cell values: use the general `dataSource` binding workflow on the renderer
   child when supported.
5. Fixed-column completeness: every `DATA_GRID_COLUMN` and
   `DATA_GRID_ADVANCE_COLUMN` has at least one direct child; default to
   `TYPOGRAPHY` for read-only values.
6. Static grid/column behavior: `attrs` only from `static_attrs`.
7. Runtime behavior: `connect_element_dynamic_attr_*` only for listed
   `dynamic_attrs`.
8. Server advanced grid: `dataType=server`, `pagination=false`, and linked
   sibling `PAGINATION` when paging is requested.
9. Apply the global final-result verification; include the grid acceptance
   criteria below.

## Grid acceptance criteria for final verification

During the AiEngine's global final-result verification, grid tasks
must additionally check the planned Tree JSON / user request against the final
grid subtree.

Must pass all of:

1. Exactly one `GRID_CONTAINER` for this screen section, with exactly one of
   `DATA_GRID` or `DATA_GRID_ADVANCE` (not both).
2. Column count matches the plan (no extras, no missing columns).
3. No duplicate `field` values among fixed columns for the same grid.
4. Every fixed `DATA_GRID_COLUMN` / `DATA_GRID_ADVANCE_COLUMN` has at least one
   direct cell child (`TYPOGRAPHY`, `TEXT_BOX`, …). Empty columns fail.
5. Requested header / panels / `PAGINATION` (server mode) exist when planned.
6. Report only what the tree actually contains — never claim five columns when
   the overview shows more, or claim every column has TYPOGRAPHY when some
   `children` arrays are empty.

If any check fails, fix the tree first; do not mark the grid task done.
