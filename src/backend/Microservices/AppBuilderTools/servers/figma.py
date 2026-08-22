"""Figma MCP — read design data and insert converted nodes into a component.

Mount: /figma/mcp

Two backends:

1. **Figma REST API** (read-only tools) — personal access token per-request
   (``figma_token`` → ``x-figma-token``). Metadata, design context, variables,
   images. No Figma Desktop / Dev Mode required.
2. **UserInterface Studio** — ``validate_figma_ui`` / ``get_figma_ui`` (read via
   upstream ``figma_get`` with ``figmaUrl`` + ``figmaToken`` from
   ``x-figma-token``) and ``create_elements_from_figma`` (convert + organ
   insert), matching the ui-builder Figma modal flow.

REST tool inputs accept either a Figma URL (``figmaUrl``) or explicit
``fileKey`` / ``nodeId``. Node ids from URLs (``1-23``) are normalized to the
REST form (``1:23``) automatically.
"""
from __future__ import annotations

import json
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

import settings
from core.figma_client import (
    FigmaConfigError,
    figma_get,
    resolve_target,
)
from core.figma_organ import figma_ui_body_to_organ
from core.request_headers import incoming_figma_token
from core.upstream import call_upstream as _call_upstream
from core.upstream import unwrap_upstream_data

mcp = FastMCP(
    settings.FIGMA_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

# Node properties worth keeping in the sparse `get_metadata` outline.
_METADATA_KEYS = ("id", "name", "type", "visible")


def _ok(data: Any) -> dict:
    return {"success": True, "data": data}


def _err(message: str, *, data: Any = None) -> dict:
    out: dict[str, Any] = {"success": False, "error": message}
    if data is not None:
        out["data"] = data
    return out


def _http_error(exc: httpx.HTTPStatusError) -> dict:
    body: Any
    try:
        body = exc.response.json()
    except Exception:
        body = exc.response.text
    status = exc.response.status_code
    hint = ""
    if status in (401, 403):
        hint = (
            " (check the figma_token in the request and that its account can open "
            "this file; variables need an Enterprise org + file_variables scope)"
        )
    elif status == 404:
        hint = " (file key or node id not found)"
    return _err(f"Figma API {status}{hint}", data=body)


async def _safe(coro_factory) -> dict:
    """Run a Figma call, mapping known failures to a uniform error envelope."""
    try:
        return _ok(await coro_factory())
    except FigmaConfigError as exc:
        return _err(str(exc))
    except httpx.HTTPStatusError as exc:
        return _http_error(exc)
    except httpx.HTTPError as exc:
        return _err(f"Figma request failed: {exc}")


def _sparse_node(node: dict, depth: int | None) -> dict:
    out: dict[str, Any] = {k: node[k] for k in _METADATA_KEYS if k in node}
    box = node.get("absoluteBoundingBox")
    if isinstance(box, dict):
        out["box"] = {
            "x": box.get("x"),
            "y": box.get("y"),
            "width": box.get("width"),
            "height": box.get("height"),
        }
    children = node.get("children")
    if isinstance(children, list) and depth != 0:
        next_depth = None if depth is None else depth - 1
        out["children"] = [_sparse_node(c, next_depth) for c in children]
    return out


@mcp.tool()
async def whoami():
    """
    Return the Figma account the request token authenticates as.

    Use this first to verify the figma_token is valid before reading a file.

    Returns:
      {"success": true, "data": {"id", "handle", "email", "img_url"}}
      {"success": false, "error": "..."}

    Read-only.
    """
    return await _safe(lambda: figma_get("/v1/me"))


@mcp.tool()
async def get_metadata(
    figmaUrl: str | None = None,
    fileKey: str | None = None,
    nodeId: str | None = None,
    depth: int | None = None,
):
    """
    Return a sparse outline (id, name, type, bounding box, children) of a Figma
    node — or the file's top-level pages when no node is given.

    This is the cheap "map" of a design. Drill into a specific frame first with
    get_metadata, then call get_design_context on the node ids you actually need
    so you don't pull a huge file into context.

    Parameters:
      - figmaUrl (optional): Full Figma URL (file key + node-id parsed from it).
      - fileKey (optional): Figma file key (overrides the one in figmaUrl).
      - nodeId (optional): Target node id. "1-23" or "1:23" both work. Omit to
        list the file's pages.
      - depth (optional): Limit how many child levels are returned.

    Returns:
      {"success": true, "data": {...sparse tree...}}
      {"success": false, "error": "..."}

    Read-only.
    """

    async def _run():
        key, node = resolve_target(figmaUrl=figmaUrl, fileKey=fileKey, nodeId=nodeId)
        params: dict[str, Any] = {}
        if depth is not None:
            params["depth"] = depth
        if node:
            params["ids"] = node
            data = await figma_get(f"/v1/files/{key}/nodes", params=params)
            nodes = data.get("nodes", {})
            return {
                "fileKey": key,
                "nodes": {
                    nid: _sparse_node(entry["document"], depth)
                    for nid, entry in nodes.items()
                    if isinstance(entry, dict) and entry.get("document")
                },
            }
        # No node → list pages (top-level canvases).
        params.setdefault("depth", 1)
        data = await figma_get(f"/v1/files/{key}", params=params)
        document = data.get("document", {})
        pages = [
            {"id": c.get("id"), "name": c.get("name"), "type": c.get("type")}
            for c in document.get("children", [])
        ]
        return {"fileKey": key, "name": data.get("name"), "pages": pages}

    return await _safe(_run)


@mcp.tool()
async def get_design_context(
    figmaUrl: str | None = None,
    fileKey: str | None = None,
    nodeId: str | None = None,
    geometry: bool = False,
):
    """
    Return the full design data (raw Figma node JSON) for a node subtree:
    layout/auto-layout, sizing, padding, spacing, fills, strokes, effects,
    corner radius, and text style/characters.

    This is the source of truth for translating a Figma frame into an AppBuilder
    component tree. It can be large — target a specific frame (nodeId) rather than
    the whole file, and call get_metadata first to pick the right node.

    Parameters:
      - figmaUrl (optional): Full Figma URL (file key + node-id parsed from it).
      - fileKey (optional): Figma file key (overrides the one in figmaUrl).
      - nodeId (optional): Target node id ("1-23" or "1:23"). Strongly recommended.
      - geometry (optional): If true, include vector path geometry (much larger).

    Returns:
      {"success": true, "data": {"fileKey", "nodes": {nodeId: <node json>}}}
      {"success": false, "error": "..."}

    Read-only.
    """

    async def _run():
        key, node = resolve_target(figmaUrl=figmaUrl, fileKey=fileKey, nodeId=nodeId)
        params: dict[str, Any] = {}
        if geometry:
            params["geometry"] = "paths"
        if node:
            params["ids"] = node
            data = await figma_get(f"/v1/files/{key}/nodes", params=params)
            nodes = data.get("nodes", {})
            return {
                "fileKey": key,
                "nodes": {
                    nid: entry.get("document")
                    for nid, entry in nodes.items()
                    if isinstance(entry, dict)
                },
            }
        data = await figma_get(f"/v1/files/{key}", params=params)
        return {"fileKey": key, "name": data.get("name"), "document": data.get("document")}

    return await _safe(_run)


@mcp.tool()
async def get_variable_defs(
    figmaUrl: str | None = None,
    fileKey: str | None = None,
):
    """
    Return the design tokens of a file: local variables/collections plus
    published styles (colors, text, effects, grids).

    Use these names/values to keep the generated component consistent with the
    design system instead of hardcoding raw hex/spacing.

    Note: local variables require an Enterprise org and a token with the
    file_variables:read scope; on other plans that part returns an error while
    styles still work.

    Parameters:
      - figmaUrl (optional): Full Figma URL.
      - fileKey (optional): Figma file key (overrides figmaUrl).

    Returns:
      {"success": true, "data": {"variables": ..., "styles": ...}}
      {"success": false, "error": "..."}

    Read-only.
    """

    async def _run():
        key, _ = resolve_target(figmaUrl=figmaUrl, fileKey=fileKey)
        result: dict[str, Any] = {"fileKey": key}
        try:
            variables = await figma_get(f"/v1/files/{key}/variables/local")
            result["variables"] = variables.get("meta", variables)
        except httpx.HTTPStatusError as exc:
            result["variables_error"] = (
                f"Figma API {exc.response.status_code} "
                "(local variables need Enterprise + file_variables:read scope)"
            )
        styles = await figma_get(f"/v1/files/{key}/styles")
        result["styles"] = styles.get("meta", styles)
        return result

    return await _safe(_run)


@mcp.tool()
async def get_image(
    figmaUrl: str | None = None,
    fileKey: str | None = None,
    nodeId: str | None = None,
    format: str = "png",
    scale: float = 2,
):
    """
    Render a node to an image and return a temporary download URL.

    Parameters:
      - figmaUrl / fileKey / nodeId: Target (nodeId required, "1-23" or "1:23").
      - format (optional): "png" (default), "jpg", "svg", or "pdf".
      - scale (optional): 0.01–4. Default 2.

    Returns:
      {"success": true, "data": {"nodeId": "<url>"}}
      {"success": false, "error": "..."}

    Note: the returned URL is short-lived — fetch it promptly.
    Read-only.
    """

    async def _run():
        key, node = resolve_target(figmaUrl=figmaUrl, fileKey=fileKey, nodeId=nodeId)
        if not node:
            raise FigmaConfigError("get_image needs a nodeId (or a figmaUrl with node-id).")
        params = {"ids": node, "format": format, "scale": scale}
        data = await figma_get(f"/v1/images/{key}", params=params)
        if data.get("err"):
            raise httpx.HTTPError(str(data["err"]))
        return {"fileKey": key, "images": data.get("images", {})}

    return await _safe(_run)


@mcp.tool()
async def get_screenshot(
    figmaUrl: str | None = None,
    fileKey: str | None = None,
    nodeId: str | None = None,
    scale: float = 2,
):
    """
    Take a PNG screenshot of a node (a get_image shortcut fixed to PNG) and
    return its temporary URL. Use it to visually inspect a frame before building.

    Parameters:
      - figmaUrl / fileKey / nodeId: Target (nodeId required).
      - scale (optional): 0.01–4. Default 2.

    Returns:
      {"success": true, "data": {"images": {nodeId: "<url>"}}}
      {"success": false, "error": "..."}

    Read-only.
    """
    return await get_image(
        figmaUrl=figmaUrl, fileKey=fileKey, nodeId=nodeId, format="png", scale=scale
    )


@mcp.tool()
async def download_assets(
    nodeIds: list[str],
    figmaUrl: str | None = None,
    fileKey: str | None = None,
    format: str = "png",
    scale: float = 2,
    includeImageFills: bool = False,
):
    """
    Render multiple nodes to images (and optionally list the file's raw image
    fills), returning temporary download URLs.

    Parameters:
      - nodeIds (required): Node ids to export ("1-23" or "1:23"). Up to ~50.
      - figmaUrl / fileKey: Target file (file key required via either).
      - format (optional): "png" (default), "jpg", "svg", or "pdf".
      - scale (optional): 0.01–4. Default 2.
      - includeImageFills (optional): Also return raw image-fill URLs keyed by ref.

    Returns:
      {"success": true, "data": {"images": {...}, "imageFills": {...}?}}
      {"success": false, "error": "..."}

    Note: URLs are short-lived. Read-only.
    """

    async def _run():
        key, _ = resolve_target(figmaUrl=figmaUrl, fileKey=fileKey)
        ids = ",".join(n.replace("-", ":") for n in nodeIds if n)
        if not ids:
            raise FigmaConfigError("download_assets needs at least one nodeId.")
        params = {"ids": ids, "format": format, "scale": scale}
        data = await figma_get(f"/v1/images/{key}", params=params)
        if data.get("err"):
            raise httpx.HTTPError(str(data["err"]))
        result: dict[str, Any] = {"fileKey": key, "images": data.get("images", {})}
        if includeImageFills:
            fills = await figma_get(f"/v1/files/{key}/images")
            result["imageFills"] = fills.get("meta", {}).get("images", {})
        return result

    return await _safe(_run)


def _invalidate_component_graph(owner: str | None) -> None:
    if not owner:
        return
    try:
        from knowledge.graph.instance import invalidate_component_graph

        invalidate_component_graph(str(owner))
    except Exception:
        pass


async def _owner_from_parent(parent_element_id: str) -> str:
    result = await _call_upstream(
        tool_name="componentElement_get",
        payload={"guid": str(parent_element_id)},
    )
    if not result.get("success"):
        raise FigmaConfigError(
            result.get("error")
            or f"Could not resolve owner component for parentElementId={parent_element_id!r}"
        )
    record = unwrap_upstream_data(result)
    if isinstance(record, dict) and isinstance(record.get("data"), dict):
        record = record["data"]
    if not isinstance(record, dict):
        raise FigmaConfigError(
            f"Element not found for parentElementId={parent_element_id!r}"
        )
    owner = record.get("ownerComponentID")
    if not owner:
        raise FigmaConfigError(
            f"Element {parent_element_id!r} has no ownerComponentID"
        )
    return str(owner)


def _parse_figma_ui_body(upstream: Any) -> dict[str, Any]:
    """Extract and JSON-parse ``figmaUIBody`` from a ``figma_get`` response.

    Accepts either:
    - Studio MCP ServiceResponse: ``{data:{figmaUIBody}, statusCode, ...}``
    - GraphQL envelope: ``{data:{figma_get:{data:{figmaUIBody}, statusCode, ...}}}``
    - Already-unwrapped ``{figmaUIBody: "..."}``
    """
    data = upstream

    # GraphQL client shape: { data: { figma_get: ServiceResponse } }
    if isinstance(data, dict) and isinstance(data.get("data"), dict):
        gql = data["data"]
        if isinstance(gql.get("figma_get"), dict):
            data = gql["figma_get"]
        elif "figmaUIBody" in gql or "FigmaUIBody" in gql:
            data = gql
        elif isinstance(gql.get("data"), dict) and (
            "figmaUIBody" in gql["data"] or "FigmaUIBody" in gql["data"]
        ):
            data = gql["data"]

    if not isinstance(data, dict):
        raise FigmaConfigError("figma_get returned an unexpected payload")

    # ServiceResponse may still wrap the body one level deeper.
    if "figmaUIBody" not in data and "FigmaUIBody" not in data:
        inner = data.get("data")
        if isinstance(inner, dict) and (
            "figmaUIBody" in inner or "FigmaUIBody" in inner
        ):
            # Prefer status from outer ServiceResponse when present.
            if data.get("isSuccessful") is False or (
                data.get("statusCode") is not None and data.get("statusCode") != 200
            ):
                raise FigmaConfigError(data.get("message") or "figma_get failed")
            data = inner

    if data.get("isSuccessful") is False or (
        data.get("statusCode") is not None and data.get("statusCode") != 200
    ):
        raise FigmaConfigError(data.get("message") or "figma_get failed")

    body_raw = data.get("figmaUIBody") or data.get("FigmaUIBody")
    if body_raw is None and isinstance(data.get("data"), dict):
        body_raw = data["data"].get("figmaUIBody") or data["data"].get("FigmaUIBody")
    if not isinstance(body_raw, str) or not body_raw.strip():
        raise FigmaConfigError("figma_get returned no figmaUIBody")

    try:
        parsed = json.loads(body_raw)
    except json.JSONDecodeError as exc:
        raise FigmaConfigError(f"figmaUIBody is not valid JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise FigmaConfigError("figmaUIBody must be a JSON object")
    return parsed


async def _fetch_figma_ui_body(*, figmaUrl: str) -> dict[str, Any]:
    """Call upstream ``figma_get`` and return the parsed ``figmaUIBody`` object.

    Token comes from the request ``figma_token`` → ``x-figma-token`` header
    (not a tool argument — keep secrets out of the model tool call).
    """
    url = (figmaUrl or "").strip()
    if not url:
        raise FigmaConfigError("figmaUrl is required.")
    token = (incoming_figma_token() or "").strip()
    if not token:
        raise FigmaConfigError(
            "figmaToken is missing. Pass figma_token on the AI request "
            "(forwarded as x-figma-token)."
        )

    figma_result = await _call_upstream(
        tool_name="figma_get",
        payload={
            "figmaUrl": url,
            "figmaToken": token,
        },
    )
    if not figma_result.get("success"):
        raise FigmaConfigError(
            figma_result.get("error") or "figma_get upstream call failed"
        )
    return _parse_figma_ui_body(figma_result.get("data"))


def _count_element_types(nodes: list[Any] | None) -> dict[str, int]:
    counts: dict[str, int] = {}

    def walk(items: list[Any] | None) -> None:
        for item in items or []:
            if not isinstance(item, dict):
                continue
            control_type = str(item.get("type") or "UNKNOWN")
            counts[control_type] = counts.get(control_type, 0) + 1
            children = item.get("children")
            if isinstance(children, list):
                walk(children)

    walk(nodes)
    return counts


@mcp.tool()
async def validate_figma_ui(
    figmaUrl: str,
):
    """
    Validate whether a Figma node can be converted to AppBuilder elements
    (upstream ``figma_get`` → ``validationResult``) — **without** returning the
    full element tree or inserting anything.

    Use this first (like the ui-builder Figma modal "بررسی" step) before
    ``get_figma_ui`` or ``create_elements_from_figma``. Cheap way to surface
    convertor errors/warnings without dumping a large tree into context.

    Parameters:
      - figmaUrl (required): Full Figma URL with node-id.

    Auth: Figma token from the request (``figma_token`` → ``x-figma-token``);
    do not pass the token as a tool argument.

    Returns:
      {"success": true, "data": {
        "figmaUrl",
        "isValid": bool,
        "validationResult": {"isValid", "errors": [...], "warnings": [...]},
        "elementCounts": {"DIV": n, "BUTTON": n, ...},
        "elementTotal": n,
        "assetCount": n,
        "componentCount": n
      }}
      {"success": false, "error": "..."}

    Read-only. ``success: true`` means the convertor call succeeded; check
    ``isValid`` / ``validationResult.errors`` for design convertability.
    """

    async def _run():
        body = await _fetch_figma_ui_body(figmaUrl=figmaUrl)
        validation = body.get("validationResult")
        if not isinstance(validation, dict):
            validation = {"isValid": True, "errors": [], "warnings": []}
        elements = body.get("elements") or []
        if not isinstance(elements, list):
            elements = []
        assets = body.get("figmaAssetsList") or []
        components = body.get("components") or []
        element_counts = _count_element_types(elements)
        return {
            "figmaUrl": figmaUrl.strip(),
            "isValid": bool(validation.get("isValid")),
            "validationResult": validation,
            "elementCounts": element_counts,
            "elementTotal": sum(element_counts.values()),
            "assetCount": len(assets) if isinstance(assets, list) else 0,
            "componentCount": len(components) if isinstance(components, list) else 0,
        }

    return await _safe(_run)


@mcp.tool()
async def get_figma_ui(
    figmaUrl: str,
):
    """
    Read a Figma node via the Studio UIEngine convertor (upstream ``figma_get``)
    and return the converted AppBuilder element tree — **without inserting** it.

    Use this when you need Figma design data (types, properties, styles, assets)
    to inspect or selectively update existing elements (e.g. copy one node's
    styles via ``update_element_style``). Prefer ``create_elements_from_figma``
    only when inserting the whole converted tree. Prefer ``validate_figma_ui``
    first if you only need convertability / errors.

    Parameters:
      - figmaUrl (required): Full Figma URL with node-id.

    Auth: Figma token from the request (``figma_token`` → ``x-figma-token``);
    do not pass the token as a tool argument.

    Returns:
      {"success": true, "data": {
        "figmaUrl",
        "elements": [...],           # ReactComponent tree (type, properties, styles, children)
        "figmaAssetsList": [...],
        "validationResult": {...},
        "components": [...]
      }}
      {"success": false, "error": "..."}

    Read-only.
    """

    async def _run():
        body = await _fetch_figma_ui_body(figmaUrl=figmaUrl)
        return {
            "figmaUrl": figmaUrl.strip(),
            "elements": body.get("elements") or [],
            "figmaAssetsList": body.get("figmaAssetsList") or [],
            "validationResult": body.get("validationResult"),
            "components": body.get("components") or [],
        }

    return await _safe(_run)


@mcp.tool()
async def create_elements_from_figma(
    parentElementId: str,
    figmaUrl: str,
    ownerComponentID: str | None = None,
    orderInParent: int = 0,
):
    """
    Convert a Figma node into AppBuilder elements and insert them under a parent
    element — same path as the ui-builder Figma modal (default append insert).

    Flow:
      1. Upstream ``figma_get`` (UIEngine convertor) with figmaUrl + figmaToken
         (token from request header)
      2. Convert ``figmaUIBody`` → organ ``componentElements`` (+ assets)
      3. Upstream ``componentOrganElement_create`` under parentElementId

    Prefer this over manually reading Figma REST tools and calling create_element
    when the Studio Figma convertor already understands the frame.

    For read-only inspection (no insert), use ``get_figma_ui`` instead.

    Parameters:
      - parentElementId (required): Existing element guid to insert under.
      - figmaUrl (required): Full Figma URL with node-id.
      - ownerComponentID (optional): Owning component guid. Derived from the
        parent element when omitted.
      - orderInParent (optional): Sibling order. Default 0.

    Auth: Figma token from the request (``figma_token`` → ``x-figma-token``);
    do not pass the token as a tool argument.

    Returns:
      {"success": true, "data": <organ create result>}
      {"success": false, "error": "...", "validationResult"? / "data"?}

    Mutating.
    """

    async def _run():
        url = (figmaUrl or "").strip()
        if not url:
            raise FigmaConfigError("figmaUrl is required.")
        if not parentElementId:
            raise FigmaConfigError("parentElementId is required.")

        owner = ownerComponentID or await _owner_from_parent(parentElementId)
        figma_body = await _fetch_figma_ui_body(figmaUrl=url)
        organ = figma_ui_body_to_organ(figma_body)

        payload: dict[str, Any] = {
            "ownerComponentID": owner,
            "parentElementId": parentElementId,
            "name": "",
            "englishName": "",
            "orderInParent": orderInParent,
            "componentElements": organ["componentElements"],
        }
        if organ["assets"]:
            payload["assets"] = organ["assets"]

        create_result = await _call_upstream(
            tool_name="componentOrganElement_create",
            payload=payload,
        )
        if not create_result.get("success"):
            raise FigmaConfigError(
                create_result.get("error")
                or "componentOrganElement_create upstream call failed"
            )

        _invalidate_component_graph(owner)
        return {
            "ownerComponentID": owner,
            "parentElementId": parentElementId,
            "figmaUrl": url,
            "created": create_result.get("data"),
            "elementCount": len(
                (organ["componentElements"].get("children") or [])
            ),
            "assetCount": len(organ["assets"]),
            "validationResult": organ.get("validationResult"),
        }

    try:
        return _ok(await _run())
    except ValueError as exc:
        # Convertor validation / empty tree — surface without wrapping as HTTP.
        return _err(str(exc))
    except FigmaConfigError as exc:
        return _err(str(exc))
    except httpx.HTTPStatusError as exc:
        return _http_error(exc)
    except httpx.HTTPError as exc:
        return _err(f"Figma request failed: {exc}")


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
