---
name: layout-grid
description: >-
  Always-on Component Design skill. LAYOUT, LAYOUT_ROW, and LAYOUT_CELL grid rules
  for every UI tree — not limited to forms.
---

# LAYOUT Grid

**Always-on for Component Design:** load with `/skills/form-building/SKILL.md` at the start of every session. Applies to all component UI trees (pages, cards, dashboards, wizards, forms) — not only when the user mentions layout or forms.

## Hierarchy (hard)

- `LAYOUT` → `LAYOUT_ROW` only
- `LAYOUT_ROW` → `LAYOUT_CELL` only
- `LAYOUT_CELL` → fields / content

Never place `LAYOUT_ROW` under `STEPER_ELEMENT`, `FORM_LOADER`, `DIV`, or any non-`LAYOUT` parent.
Never place `LAYOUT_CELL` under `LAYOUT` (skipping `LAYOUT_ROW`).

`create_*` / paste / move **reject** illegal placements via registry `can_place`.

## LAYOUT_CELL Attributes

- Every `LAYOUT_CELL` must have `xs`, `sm`, `md`, `lg`, `xl` in **attrs** (not style)
- `xs` is required; use all breakpoints when possible

## 12-Column Grid

Values per breakpoint within each `LAYOUT_ROW` must sum to **12**.

| Pattern | Example |
|---------|---------|
| Two columns (xs) | `xs: 6` + `xs: 6` |
| Three columns (md) | `md: 4` + `md: 4` + `md: 4` |
| Full width | `xs: 12` |
| Invalid | `xs: 1` + `xs: 1` (sum ≠ 12) |
| Valid | `xs: 5` + `xs: 7` |

## Forms

Forms may use two-column or three-column layouts based on field grouping and complexity.
Prefer balanced, consistent distributions unless design requires otherwise.

Canonical form path: `FORM_LOADER` → `LAYOUT` → `LAYOUT_ROW` → `LAYOUT_CELL` → FORM fields.
Multi-step: inside each `STEPER_ELEMENT`, start with `LAYOUT` (not bare `LAYOUT_ROW`).

## Planning

Set `meta.usesLayout=true` in Tree JSON when using this hierarchy.
Load `tree-planning` skill for the full JSON contract.
Validate with `validate_element_tree_plan(tree, check_attributes=true)` before create.

---

## Build the scaffold first — then place fields

The grid **structure** (`LAYOUT` → `LAYOUT_ROW` → `LAYOUT_CELL`) must exist and be valid **before** you worry about which field sits in which cell.

| Step | What |
|------|------|
| 1 | Plan the **full** target Tree JSON (rows, cells, `xs`/`spacing`/`container`) |
| 2 | `validate_element_tree_plan(tree, check_attributes=true)` until `valid: true` |
| 3 | Create the scaffold — prefer **`create_nested_elements`** with the validated tree |
| 4 | Place existing fields — **`move_element`** into the correct `LAYOUT_CELL` guids is fine |

**`move_element` on form fields is OK.** Use it to put fields into cells that already exist in a valid hierarchy. The problem is building or leaving an **invalid scaffold** (missing `LAYOUT`, orphan `LAYOUT_ROW`, duplicate `FORM_LOADER`), not moving fields.

---

## Fixing layout (columns, spacing, rows)

When the user says layout/spacing/columns are wrong — **do not patch blindly** (delete row → create row → fail → delete again).

### Required workflow

1. `sync_component_graph` + `get_component_tree_overview` — see what exists (guids, hierarchy gaps).
2. Plan the **target** Tree JSON for the whole form/section — rows, cells per row, breakpoint widths, spacing attrs.
3. **`validate_element_tree_plan(tree)`** until valid — **before any structural mutation**.
4. Execute in two phases:
   - **Phase A — scaffold:** create missing `LAYOUT` / `LAYOUT_ROW` / `LAYOUT_CELL` nodes from the validated plan (`create_nested_elements` or targeted `create_element`). Fix hierarchy gaps; do **not** add a second `FORM_LOADER` when one already exists.
   - **Phase B — fields:** `move_element` existing FORM fields into the target `LAYOUT_CELL` guids. Update attrs (`xs`, `spacing`, `container`, …) with `update_element_attrs`.

### Anti-patterns (layout repair)

| Never | Why |
|-------|-----|
| `create_element(FORM_LOADER)` when a FORM_LOADER already wraps the form | Creates duplicate forms; fix the existing subtree |
| Bare `create_element(FORM_LOADER)` then ignore organ children | Organ injects `LAYOUT_ROW`→`LAYOUT_CELL`; reuse them (move under `LAYOUT`) or use `create_nested_elements(FORM_LOADER, [LAYOUT…])` |
| `LAYOUT_ROW` directly under `FORM_LOADER` | Registry prefers `LAYOUT` parent; insert `LAYOUT` and move the row under it |
| Delete/create/move in a loop without a validated target tree | Causes orphan rows, empty cells, wasted tool calls |
| One field per trial `create_element` for a **new** grid | Use `create_nested_elements` for the scaffold |
| Skip `validate_element_tree_plan` before structural changes | Illegal parent/child pairs fail at runtime |

### When to rebuild vs move

| Situation | Approach |
|-----------|----------|
| Missing `LAYOUT`, wrong hierarchy, empty orphan rows | Phase A: add/fix scaffold from validated Tree JSON |
| Valid `LAYOUT` → `LAYOUT_ROW` → `LAYOUT_CELL` but fields in wrong cells | Phase B only: `move_element` into correct cells |
| Entire form subtree is unusable (after impact check) | Delete old FORM_LOADER subtree, one `create_nested_elements` with full validated Tree JSON |
