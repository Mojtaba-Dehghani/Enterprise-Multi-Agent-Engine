---
name: catalog-pages-layouts
description: >-
  Create and update pages and layouts in the app catalog. Covers route paths
  (segment JSON), and wiring pages to layouts.
---

# Catalog — Pages & Layouts

Load this skill before `create_page`, `update_page`, `create_layout`, or `update_layout`.

## MCP server
**component-catalog-server**

## Route path (`path` parameter)

Tools accept a human-readable route path; the server converts it to `segment` JSON internally.

| Path syntax | Segment type | Example |
|-------------|--------------|---------|
| `/staticPart` | `STATIC` | `/product` → `{type:"STATIC", value:"product"}` |
| `/:paramName` | `DYNAMIC` | `/:productId` → `{type:"DYNAMIC", value:"productId"}` |
| `?key=value` | `QUERY_STRING` | `?tab=info` → `{type:"QUERY_STRING", value:"tab", queryValue:"info"}` |

### Examples

```
create_page(
  englishName="productDetail",
  path="/product/:productId",
  name="جزئیات محصول"
)

create_layout(
  englishName="mainShell",
  path="/",
  name="قالب اصلی"
)
```

**Always provide `path` and `name`** on create — both are required. `path` is also required on update.

## Page ↔ LAYOUT wiring

| Tool | Parameter | Meaning |
|------|-----------|---------|
| `create_page` | `listOfLayoutIds` | LAYOUT GUIDs this page uses |
| `update_page` | `pageLayouts` | LAYOUT GUIDs this page uses |
| `create_layout` | `listOfPageIds` | Page GUIDs that use this layout |

### Typical flow
1. `list_layouts` / `list_pages` — discover existing GUIDs
2. Create page or layout with `path`
3. Wire relationships in the same call or a follow-up update

Example — page with layout:
```
create_page(
  englishName="dashboard",
  path="/dashboard",
  name="داشبورد",
  listOfLayoutIds=["<layout-guid>"]
)
```

Example — layout assigned to pages:
```
create_layout(
  englishName="appShell",
  path="/",
  name="پوسته اپ",
  listOfPageIds=["<page-guid-1>", "<page-guid-2>"]
)
```

## Update rules
- `update_page` always requires `guid` + `path`
- `update_layout` always requires `guid` + `path`
- Only send `pageLayouts` / other optional fields when you intend to change them

## After create — design handoff

Creating a page or layout also creates a **backing component**. Two GUIDs matter:

| GUID | Source | Use for |
|------|--------|---------|
| **Page / layout guid** | `create_*` → `data.data` | catalog identity |
| **Backing component guid** | `resolve_component` → `data.guid` | **task brief / `component_id` in design tools** |

After `create_page`:
```
resolve_component(resourceType="PAGE", resourceGuid="<page-guid>")
task → componentDesigner   # pass data.guid as component_id in brief
```

After `create_layout`:
```
resolve_component(resourceType="LAYOUT", resourceGuid="<layout-guid>")
task → componentDesigner
```

## After mutations
Call `invalidate_app_graph_cache()` (knowledge-server).
