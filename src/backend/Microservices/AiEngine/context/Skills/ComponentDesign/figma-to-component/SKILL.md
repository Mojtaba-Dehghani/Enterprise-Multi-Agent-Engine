---
name: figma-to-component
description: >-
  Use Studio Figma convertor tools (validate_figma_ui, get_figma_ui,
  create_elements_from_figma) for AppBuilder element work from a Figma URL.
  REST Figma tools are last-resort fallback only.
---

# Figma → AppBuilder

Load this skill whenever the user provides a **Figma link**
(`https://www.figma.com/design/<fileKey>/...?node-id=<id>`) or asks to
validate / inspect / insert / sync styles from Figma into the current component.

## HARD rule — prefer Studio convertor tools

For **AppBuilder element information and insertion**, always prefer these three
tools (same path as the ui-builder Figma modal):

| Tool | Mutates? | When |
|------|----------|------|
| `validate_figma_ui` | No | Check convertability / errors (modal «بررسی») |
| `get_figma_ui` | No | Read converted tree (types, properties, styles) — **edit / selective update** |
| `create_elements_from_figma` | Yes | Insert the whole converted tree under a parent |

**Do not** default to Figma REST tools (`get_metadata`, `get_design_context`, …)
or hand-build the tree with `create_element` / `create_nested_elements` when the
Studio convertor path is available (`figmaUrl` + request `figma_token`).

REST tools exist for rare cases only (see § Fallback). They return raw Figma
JSON — not AppBuilder element shapes — so they are worse for insert/edit of
registry elements.

## Required inputs

| Input | Required for | Notes |
|-------|--------------|-------|
| `figmaUrl` | All three tools | Full URL including `node-id`. Always pass explicitly. |
| `parentElementId` | `create_elements_from_figma` only | Existing canvas element guid to insert under. |
| `ownerComponentID` | Optional on insert | Derived from parent when omitted. |

**Auth:** Figma personal access token comes from the AI request field `figma_token`
(forwarded as `x-figma-token`). Do **not** pass `figmaToken` / `figmaProviderId`
as tool arguments — keep secrets out of the model tool call.

If Studio tools fail with a missing-token error, tell the user to select / provide
a Figma token in the chat UI — do **not** invent a provider guid.

## Decide the scenario (do not always insert)

The user often pastes a Figma URL **without** wanting a full paste of the frame.
Pick the tool from intent:

### 1) Validate only
User asks: «این فیگما اوکیه؟» / «قابل تبدیله؟» / check errors before building.

```
validate_figma_ui(figmaUrl=<URL>)
```

- Returns `isValid`, `validationResult.errors` / `warnings`, light counts
  (`elementCounts`, `elementTotal`, `assetCount`) — **no full tree**.
- If `isValid` is false → report errors/warnings in the user's language; **do not**
  call `create_elements_from_figma`.
- `success: true` only means the convertor call worked; always check `isValid`.

### 2) Inspect / edit / selective update (most common non-insert case)
User asks: update styles of one control, match padding/colors from Figma, compare
existing canvas to Figma, copy one node's attrs — **not** «کل فریم را درج کن».

```
get_figma_ui(figmaUrl=<URL>)
```

- Returns `elements[]` with `nodeId`, `name`, `type`, `properties`, `styles`,
  `children`, plus `figmaAssetsList` and `validationResult`.
- Find the relevant node(s) in that tree (by `name` / `type` / `nodeId`).
- Map to an existing canvas element via `find_component_elements` /
  `sync_component_graph` (match by englishName / structure — never invent guids).
- Apply targeted mutations: `update_element_style`, `update_element_attrs`, …
  (orchestrator: delegate writes to `componentExecutor`).
- **Never** call `create_elements_from_figma` for a selective style/attr edit.

### 3) Full insert (append under parent)
User asks: «این فریم را اضافه کن» / «از فیگما بساز» / paste the design into the
component (same as modal «افزودن»).

1. Prefer `validate_figma_ui` first; stop if invalid.
2. Then insert (executor only / orchestrator via `task`):

```
create_elements_from_figma(
  figmaUrl=<URL>,
  parentElementId=<guid>,
  # optional: ownerComponentID, orderInParent
)
```

- One shot: upstream `figma_get` → organ convert → `componentOrganElement_create`.
- Default mode = **append** (no REPLACE / UPDATE / componentNodeBehavior).
- Prefer this over N× `create_element` / `create_nested_elements` when converting
  a Figma frame the Studio convertor already understands.

## Orchestrator vs executor

| Agent | May call |
|-------|----------|
| `componentDesigner` (UI) | `validate_figma_ui`, `get_figma_ui` (read). Mutations via `task` → `componentExecutor`. |
| `componentExecutor` | All three: validate / get / **create_elements_from_figma**, plus element update tools. |

Orchestrator briefs for Figma must state the scenario clearly, e.g.:

- `Validate only: validate_figma_ui(...)`
- `Selective update: get_figma_ui(...) then update_element_style on <guid>`
- `Full insert: create_elements_from_figma(figmaUrl, parentElementId)`

## Fallback path (REST — last resort only)

Use Figma REST tools **only** when:

- Studio convertor tools fail (token missing, convertor error, auth), **and**
- the user still wants progress from raw design data, **or**
- the task is purely visual (`get_screenshot`) / token listing outside AppBuilder types.

| REST tool | Purpose |
|-----------|---------|
| `whoami` | Token sanity check |
| `get_metadata` | Sparse Figma outline |
| `get_design_context` | Raw Figma node JSON |
| `get_variable_defs` | Variables / styles |
| `get_image` / `get_screenshot` | Temporary render URL |
| `download_assets` | Multi-node export URLs |

> Pass the **exact same `figmaUrl`** on every REST call (stateless). Never call
> with `figmaUrl=null` / `fileKey=null`.

Manual rebuild after REST (only if convertor unavailable):

1. `get_metadata` → `get_design_context`
2. Map to registry types (`search_element_types` / `get_elementType_data`)
3. `validate_element_tree_plan(tree)` until valid
4. `create_nested_elements` / `create_element`

## Anti-patterns

- Inserting the whole frame when the user only asked to change one style.
- Using `get_design_context` + hand-built Tree JSON when `get_figma_ui` /
  `create_elements_from_figma` would work.
- Calling `create_elements_from_figma` without `parentElementId`.
- Passing `figmaProviderId` or the raw Figma token as a tool argument.
- Ignoring `validate_figma_ui` / `validationResult` errors and inserting anyway.
- Passing `englishName` where an element **guid** is required for updates.
- Dumping huge REST JSON back to the user — extract only needed styles/facts.

## Notes

- Studio tools need **`figmaUrl`** plus request **`figma_token`** (header to MCP).
- REST image URLs are short-lived.
- Match the user's language in explanations.
