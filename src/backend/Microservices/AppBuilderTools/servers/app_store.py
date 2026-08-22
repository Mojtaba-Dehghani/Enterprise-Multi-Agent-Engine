"""App Store MCP — Public Data (داده عمومی) lifecycle.

Mount: /app-store/mcp

App Store is app-level shared state (not an app marketplace). Each store has
properties (typed values) and methods (Zustand-like setters). Components bind
to properties and call methods from events.
"""
from __future__ import annotations

from typing import Literal

from mcp.server.fastmcp import FastMCP

import settings
from core.upstream import call_upstream as _call_upstream

mcp = FastMCP(
    settings.APP_STORE_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

# AppStorePropertyType: String=0, Number=1, Boolean=2, Array=3, Object=4
PropertyType = Literal["STRING", "NUMBER", "BOOLEAN", "ARRAY", "OBJECT"]
# Upstream field is misspelled ``presist`` (0 = no, 1 = persist in browser)
PersistFlag = Literal[0, 1]


# =========================================================
# ----------------------- Store ---------------------------
# =========================================================


@mcp.tool()
async def list_app_stores(name: str | None = None):
    """
    List Public Data stores (App Store / داده عمومی) in the current app.

    Use first to discover store GUIDs before reading properties/methods or
    binding elements/events.

    Parameters:
      - name (optional): Filter by display name.

    Read-only. No mutation.
    """
    payload: dict = {}
    if name:
        payload["name"] = name
    return await _call_upstream(tool_name="appStore_list", payload=payload)


@mcp.tool()
async def get_app_store(guid: str):
    """
    Get one Public Data store by GUID.

    Parameters:
      - guid (required): App Store GUID.

    Read-only. No mutation.
    """
    if not guid:
        return {"success": False, "error": "guid is required"}
    return await _call_upstream(tool_name="appStore_get", payload={"guid": guid})


@mcp.tool()
async def create_app_store(
    name: str,
    englishName: str,
    persist: PersistFlag = 0,
):
    """
    Create a Public Data store (داده عمومی).

    Parameters:
      - name (required): Display label (any language).
      - englishName (required): Programmatic key (immutable after create in UI).
      - persist (optional): 0 = session only, 1 = keep values in the browser.
        Upstream field name is ``presist`` (typo preserved).

    Capture the returned store ``guid`` for properties/methods.
    """
    if not name or not englishName:
        return {"success": False, "error": "name and englishName are required"}
    return await _call_upstream(
        tool_name="appStore_create",
        payload={
            "name": name,
            "englishName": englishName,
            "presist": int(persist),
        },
    )


@mcp.tool()
async def update_app_store(
    guid: str,
    name: str | None = None,
    englishName: str | None = None,
    persist: PersistFlag | None = None,
):
    """
    Update a Public Data store (partial).

    Parameters:
      - guid (required): Store GUID.
      - name / englishName / persist (optional): Fields to change.
        ``persist`` maps to upstream ``presist``.
    """
    if not guid:
        return {"success": False, "error": "guid is required"}
    payload: dict = {"guid": guid}
    if name is not None:
        payload["name"] = name
    if englishName is not None:
        payload["englishName"] = englishName
    if persist is not None:
        payload["presist"] = int(persist)
    return await _call_upstream(tool_name="appStore_update", payload=payload)


@mcp.tool()
async def update_app_store_code(guid: str, code: str):
    """
    Update the store-level code blob for a Public Data store.

    Prefer property/method tools for normal CRUD. Use this only when editing
    the store's aggregate code field.
    """
    if not guid:
        return {"success": False, "error": "guid is required"}
    return await _call_upstream(
        tool_name="appStoreCode_update",
        payload={"guid": guid, "code": code},
    )


@mcp.tool()
async def delete_app_store(guid: str, deleteWithDependency: bool = False):
    """
    Delete a Public Data store.

    Parameters:
      - guid (required): Store GUID.
      - deleteWithDependency (optional): Also remove dependent bindings.
    """
    if not guid:
        return {"success": False, "error": "guid is required"}
    return await _call_upstream(
        tool_name="appStore_delete",
        payload={"guid": guid, "deleteWithDependency": deleteWithDependency},
    )


# =========================================================
# --------------------- Properties ------------------------
# =========================================================


@mcp.tool()
async def list_app_store_properties(appStoreId: str):
    """
    List properties (مقادیر) of a Public Data store.

    Parameters:
      - appStoreId (required): Parent store GUID.

    Read-only. No mutation.
    """
    if not appStoreId:
        return {"success": False, "error": "appStoreId is required"}
    return await _call_upstream(
        tool_name="appStoreProperty_list",
        payload={"appStoreId": appStoreId},
    )


@mcp.tool()
async def get_app_store_property(guid: str):
    """Get one Public Data property by GUID. Read-only."""
    if not guid:
        return {"success": False, "error": "guid is required"}
    return await _call_upstream(
        tool_name="appStoreProperty_get",
        payload={"guid": guid},
    )


@mcp.tool()
async def create_app_store_property(
    appStoreId: str,
    name: str,
    englishName: str,
    propretyType: PropertyType = "STRING",
    value: str | None = None,
    createMethod: bool = False,
    code: str | None = None,
    parameterCount: int | None = None,
):
    """
    Create a property on a Public Data store.

    Parameters:
      - appStoreId (required): Parent store GUID.
      - name / englishName (required): Display + programmatic names.
      - propretyType (optional): String | Number | Boolean | Array | Object
        (upstream spelling ``propretyType``).
      - value (optional): Initial value (stringified).
      - createMethod (optional): Also create a default setter method.
      - code / parameterCount (optional): Used when createMethod is true.

    Default setter shape when createMethod=true:
      ``(englishName) => { set(state => ({ ...state, englishName })) }``
    """
    if not appStoreId or not name or not englishName:
        return {
            "success": False,
            "error": "appStoreId, name and englishName are required",
        }
    payload: dict = {
        "appStoreId": appStoreId,
        "name": name,
        "englishName": englishName,
        "propretyType": propretyType,
        "createMethod": createMethod,
    }
    if value is not None:
        payload["value"] = value
    if createMethod:
        payload["code"] = code or (
            f"({englishName}) => {{ set( state => ({{ ...state , {englishName}  }}) ) }}"
        )
        payload["parameterCount"] = (
            parameterCount if parameterCount is not None else 1
        )
    elif code is not None:
        payload["code"] = code
    if parameterCount is not None and not createMethod:
        payload["parameterCount"] = parameterCount
    return await _call_upstream(
        tool_name="appStoreProperty_create",
        payload=payload,
    )


@mcp.tool()
async def update_app_store_property(
    guid: str,
    appStoreId: str,
    name: str | None = None,
    englishName: str | None = None,
    propretyType: PropertyType | None = None,
    value: str | None = None,
):
    """
    Update a Public Data property (partial).

    Parameters:
      - guid / appStoreId (required).
      - name / englishName / propretyType / value (optional).
    """
    if not guid or not appStoreId:
        return {"success": False, "error": "guid and appStoreId are required"}
    payload: dict = {"guid": guid, "appStoreId": appStoreId}
    if name is not None:
        payload["name"] = name
    if englishName is not None:
        payload["englishName"] = englishName
    if propretyType is not None:
        payload["propretyType"] = propretyType
    if value is not None:
        payload["value"] = value
    return await _call_upstream(
        tool_name="appStoreProperty_update",
        payload=payload,
    )


@mcp.tool()
async def delete_app_store_property(guid: str, deleteWithDependency: bool = False):
    """Delete a Public Data property."""
    if not guid:
        return {"success": False, "error": "guid is required"}
    return await _call_upstream(
        tool_name="appStoreProperty_delete",
        payload={"guid": guid, "deleteWithDependency": deleteWithDependency},
    )


# =========================================================
# ----------------------- Methods -------------------------
# =========================================================


@mcp.tool()
async def list_app_store_methods(appStoreId: str):
    """
    List methods (توابع) of a Public Data store.

    Parameters:
      - appStoreId (required): Parent store GUID.

    Read-only. No mutation.
    """
    if not appStoreId:
        return {"success": False, "error": "appStoreId is required"}
    return await _call_upstream(
        tool_name="appStoreMethod_list",
        payload={"appStoreId": appStoreId},
    )


@mcp.tool()
async def get_app_store_method(guid: str):
    """Get one Public Data method by GUID. Read-only."""
    if not guid:
        return {"success": False, "error": "guid is required"}
    return await _call_upstream(
        tool_name="appStoreMethod_get",
        payload={"guid": guid},
    )


@mcp.tool()
async def create_app_store_method(
    appStoreId: str,
    name: str,
    englishName: str,
    code: str | None = None,
    parameterCount: int = 0,
):
    """
    Create a method on a Public Data store.

    Method code is Zustand-like, e.g.:
      ``(value) => { set(state => ({ ...state, field: value })) }``

    Parameters:
      - appStoreId / name / englishName (required).
      - code (optional): Function body; defaults to empty set template.
      - parameterCount (optional): 0–10 parameter slots.
    """
    if not appStoreId or not name or not englishName:
        return {
            "success": False,
            "error": "appStoreId, name and englishName are required",
        }
    n = max(0, min(10, int(parameterCount)))
    params = ", ".join(f"p{i}" for i in range(n)) if n else ""
    default_code = f"({params}) => {{ set(state => ({{ ...state }})) }}"
    return await _call_upstream(
        tool_name="appStoreMethod_create",
        payload={
            "appStoreId": appStoreId,
            "name": name,
            "englishName": englishName,
            "code": code if code is not None else default_code,
            "parameterCount": n,
        },
    )


@mcp.tool()
async def update_app_store_method(
    guid: str,
    appStoreId: str,
    name: str | None = None,
    englishName: str | None = None,
    code: str | None = None,
):
    """Update a Public Data method (partial). ``guid`` and ``appStoreId`` required."""
    if not guid or not appStoreId:
        return {"success": False, "error": "guid and appStoreId are required"}
    payload: dict = {"guid": guid, "appStoreId": appStoreId}
    if name is not None:
        payload["name"] = name
    if englishName is not None:
        payload["englishName"] = englishName
    if code is not None:
        payload["code"] = code
    return await _call_upstream(
        tool_name="appStoreMethod_update",
        payload=payload,
    )


@mcp.tool()
async def delete_app_store_method(guid: str, deleteWithDependency: bool = False):
    """Delete a Public Data method."""
    if not guid:
        return {"success": False, "error": "guid is required"}
    return await _call_upstream(
        tool_name="appStoreMethod_delete",
        payload={"guid": guid, "deleteWithDependency": deleteWithDependency},
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
