---
name: parallel-orchestration
description: Use write_todos and task delegation to componentExecutor without overlapping or duplicate work.
---

# Parallel Orchestration

How to use `write_todos` + `task` → `componentExecutor` **without duplicating work**.

**Always-on (Component Design):** before any `write_todos` / `task`, ensure `/skills/form-building/SKILL.md` and `/skills/layout-grid/SKILL.md` were already loaded this session — required for all UI work, not only forms.

---

## No overlapping tasks (read first)

**The #1 cause of duplicate elements is overlapping executor tasks.**

Each `task` → `componentExecutor` must have a scope that **does not intersect** with any other task in the same plan:

| Allowed | Not allowed |
|---------|-------------|
| Task 1: header only | Task 1: username + password |
| Task 2: sidebar only | Task 2: password + button (password overlaps Task 1) |
| Task 3: main content only | Task 3: full login form (overlaps Task 1 and 2) |

**Before delegating**, ask for each pair of todos/tasks: *"Do these two create any of the same elements or roles?"* If yes → merge into one task or redraw boundaries.

Rules:

1. One element role → **one task only** (one username field, one password field, one submit button).
2. Do not split by control type ("task for inputs", "task for buttons") when they belong to one form — use **one task for the whole form**.
3. After any task completes, `sync_component_graph` before the next — never assume the tree is still empty.
4. When in doubt: **one task**, one `create_nested_elements`, one brief.

---

## Golden rules

1. **Plan the full tree first** — one validated Tree JSON before any `write_todos`
2. **Partition tasks by disjoint subtrees** — two tasks must not create the same element type/role
3. **Re-sync between phases** — after executor work, `sync_component_graph` before the next delegation
4. **Small UIs = serial** — login forms, simple dialogs, single cards → **one task total**

---

## When to use parallel tasks

| Scenario | Parallel? | Tasks |
|----------|-----------|-------|
| Login / sign-in form | **No** | 1 task — see form-building skill |
| Simple form (≤ 10 controls) | **No** | 1 task |
| Large dashboard (header + sidebar + main + footer) | Yes | 1 task per **region** (no overlap) |
| Multi-step wizard (already separate containers) | Yes | 1 task per **step container** that does not exist yet |
| User only asked for one feature | **No** | 1 task |

**Rule of thumb:** if the whole UI fits in one screen and one Tree JSON, use **one** executor task.

---

## Login form — correct orchestration

User prompt: *«یک کامپوننت برای لاگین به سامانه بساز»*

### Correct (1 todo, 1 task)

```
write_todos:
  - id: login-form
    status: pending
    content: Create full login form (FORM_LOADER + username + password + optional checkbox + submit) via create_nested_elements

task → componentExecutor:
  "Build entire login form in one create_nested_elements call. Tree JSON: {...}"
```

### Wrong (causes 5× username, 5× password)

```
write_todos:
  - Create username field
  - Create password field
  - Create submit button
  - Create checkbox
  - Style the form

task → componentExecutor (parallel):
  Task A: username + password
  Task B: password + button + checkbox
  Task C: full login layout
```

Tasks overlap on password/username → duplicate elements in upstream (tools always INSERT).

---

## How to split large pages safely

Only when the tree has **clear, non-overlapping** regions:

```
Page root (existing guid)
├── Region A: Header     → Task 1 (only Header subtree)
├── Region B: Sidebar    → Task 2 (only Sidebar subtree)
└── Region C: Main       → Task 3 (only Main subtree)
```

Each task brief must include:

- `component_id`
- Exact `parentElementId` (existing guid for that region's attachment point)
- Subtree JSON **only for that region**
- Explicit: *"Do not create elements outside this subtree"*

After Task 1 completes:

1. `sync_component_graph(component_id)`
2. `get_component_tree_overview` — note new guids
3. Task 2 uses **fresh** parent guids from overview, not guessed ids

---

## write_todos template (large page)

```yaml
todos:
  - id: region-header
    content: "Create header bar subtree under parentElementId=<header-parent-guid>"
  - id: region-main
    content: "Create main content subtree under parentElementId=<main-parent-guid>"
  - id: region-footer
    content: "Create footer subtree under parentElementId=<footer-parent-guid>"
```

Execute **sequentially** unless regions are truly independent **and** attach to different existing parents. Prefer sequential for forms and wizards.

---

## Incremental work on existing components

If `find_component_elements` shows partial UI already exists:

1. Do **not** re-run a full "build login form" task
2. Plan only **missing** nodes (gap analysis vs Tree JSON)
3. One task with minimal `create_element` / small `create_nested_elements` for gaps only

Example: username + password exist, button missing → single task: create BUTTON under the correct LAYOUT_CELL only.

---

## Checklist before `write_todos`

- [ ] Always-on skills loaded this session: `form-building` + `layout-grid` (+ registry / tree-planning)
- [ ] `sync_component_graph(component_id)` done
- [ ] Existing elements inspected (`find_component_elements` / tree overview)
- [ ] Tree JSON validated (`validate_element_tree_plan` with `check_attributes=true`)
- [ ] Brief includes pasted `Tree JSON:` (never prose-only for structural UI)
- [ ] Prefer **1 task** for a single screen / form / wizard
- [ ] Each todo maps to a **disjoint** subtree (no shared field names/roles)
- [ ] Executor briefs specify `create_nested_elements` for new parent + multiple children

---

## After all tasks

1. `sync_component_graph(component_id)`
2. Verify counts (login: ≤2 TEXT_BOX, ≤1 CHECK_BOX, ≤1 BUTTON)
3. `invalidate_component_graph_cache(component_id)`

If counts are wrong, **do not** spawn more parallel tasks — inspect tree, then one corrective task for missing pieces only.
