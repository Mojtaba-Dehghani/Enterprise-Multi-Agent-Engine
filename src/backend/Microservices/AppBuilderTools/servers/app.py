"""App MCP — application (App) entity lifecycle.

Mount: /app/mcp

This server operates one level *above* the component catalog. It creates,
lists, reads, and edits the App entity itself (name, type, settings, default
page). Catalog work (pages, layouts, components) lives on
component-catalog-server (/component-catalog/mcp); single-component work lives
on component-server (/component/mcp).
"""
from __future__ import annotations

from typing import Literal

from mcp.server.fastmcp import FastMCP

import settings
from core.create_envelope import with_created_resource
from core.upstream import call_upstream as _call_upstream, unwrap_upstream_data

mcp = FastMCP(
    settings.APP_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

# AppType: 0 = RemoteApp, 1 = MiniApp
AppType = Literal[0, 1]
# LoginType: 0 = Sso, 1 = Pass, 2 = SsoAndPass, 3 = Otp, 4 = TwoStepAuthentication
LoginType = Literal[0, 1, 2, 3, 4]
# AppAuthenticationType: 0 = None, 1 = Basic
AuthenticationType = Literal[0, 1]
# AppModel: 0 = InPortal, 1 = Independent, 2 = IndependentFromPortal
AppModel = Literal[0, 1, 2]
# MultiLanguageEnum: 0 = Single, 1 = Multi
MultiLanguage = Literal[0, 1]
# SocketOperationEnum: 0 = HaveNotSocket, 1 = HaveSocket
SocketOperation = Literal[0, 1]


# =========================================================
# ----------------------- App List ------------------------
# =========================================================


@mcp.tool()
async def list_apps(
    # searchText: str | None = None,
    name: str | None = None,
    englishName: str | None = None,
):
    """
    List applications in the current workspace.

    Use this first to discover an existing app GUID before reading or editing
    it. To work *inside* an app (pages, layouts, components), switch to the
    app-level flow once you have its GUID.

    Parameters:
      - name (optional): Filter by display name.
      - englishName (optional): Filter by programmatic key.

    Returns:
      {"success": true, "data": [...]}  — list of app records
      {"success": false, "error": "..."}

    Read-only. No mutation.
    """
    payload: dict = {}
    # if searchText:
    #     payload["searchText"] = searchText
    if name:
        payload["name"] = name
    if englishName:
        payload["englishName"] = englishName
    return await _call_upstream(tool_name="app_list", payload=payload)


@mcp.tool()
async def get_app(guid: str):
    """
    Get a single application by its GUID.

    Use after list_apps when you need full metadata (name, englishName, type,
    settings, default pages/layouts) for one app.

    Parameters:
      - guid (required): App GUID.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}

    Read-only. No mutation.
    """
    return await _call_upstream(tool_name="app_get", payload={"guid": guid})


@mcp.tool()
async def get_app_setting(guid: str):
    """
    Get the settings of a single application by its GUID.

    Returns presentation/runtime settings: meta title/description, primary
    color, fav icon, default language, fonts, design system, theme, etc.

    Parameters:
      - guid (required): App GUID.

    Read-only. No mutation.
    """
    return await _call_upstream(tool_name="appsetting_get", payload={"guid": guid})


# =========================================================
# ---------------------- App Mutations --------------------
# =========================================================


@mcp.tool()
async def create_app(
    name: str,
    englishName: str,
    description: str | None = None,
):
    """
    Create a new application in the workspace.

    Create when the user asks for a brand-new app/product. After creation,
    continue building inside the app (pages, layouts, components) using the
    returned app GUID.

    Parameters:
      - name (required): Display label (any language, max 120 chars).
      - englishName (required): Unique programmatic key. **Must** be PascalCase:
        letters only (A-Z, a-z) — no digits, spaces, underscores or symbols —
        and **start with an uppercase letter**. Length 3–120.
        Valid: "Crm", "Shop", "ProductCatalog". Invalid: "crm", "shop1", "my_app".
        If the user gives a non-conforming name, convert it (e.g. "shop" → "Shop",
        "my app" → "MyApp") before calling.
      - description (optional): Human-readable description.

    Returns:
      {"success": true, "data": {...}}  — includes new app guid
      {"success": false, "error": "..."}
    """
    payload: dict = {
        "name": name,
        "englishName": englishName,
        "appType": 1,
    }
    if description is not None:
        payload["description"] = description
    result = await _call_upstream(tool_name="app_create", payload=payload)
    # app_create returns the new app GUID as unwrapped data string
    guid = unwrap_upstream_data(result)
    if isinstance(guid, str):
        return with_created_resource(result, "app", guid)
    return result


@mcp.tool()
async def update_app(
    guid: str,
    name: str | None = None,
    description: str | None = None,
):
    """
    Update an existing application (partial update).

    Only send fields you want to change. Omitted fields keep their current
    values on the server.

    Parameters:
      - guid (required): App GUID to update.
      - name (optional): New display label.
      - description (optional): New description text.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}
    """
    payload: dict = {"guid": guid}
    if name is not None:
        payload["name"] = name
    # if address is not None:
    #     payload["address"] = address
    if description is not None:
        payload["description"] = description
    # if icon is not None:
    #     payload["icon"] = icon
    # if socketOperation is not None:
    #     payload["socketOperation"] = socketOperation
    # if projectGatewayGuid is not None:
    #     payload["projectGatewayGuid"] = projectGatewayGuid
    return await _call_upstream(tool_name="app_update", payload=payload)


@mcp.tool()
async def update_app_setting(
    guid: str,
    metaTitle: str | None = None,
    metaDescription: str | None = None,
    defaultLanguage: str | None = None,
    defaultTheme: int | None = None,
    designSystemGuid: str | None = None,
):
    """
    Update an application's settings (partial update).

    Use for presentation/runtime configuration: SEO meta, primary color, fav
    icon, default language, theme, **design system**, accessibility widget.

    **CRITICAL:** every app must have ``designSystemGuid`` set to the Design
    System it uses. Without it, theme colors/variants will not apply at runtime.
    Resolve the GUID via ``list_design_systems`` on design-system-server.

    Parameters:
      - guid (required): App GUID.
      - metaTitle / metaDescription (optional): SEO meta.
      - defaultLanguage (optional): Default language code.
      - defaultTheme (optional): App theme type.
      - designSystemGuid (optional): Design System GUID to bind to this app.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}
    """
    payload: dict = {"guid": guid}
    if metaTitle is not None:
        payload["metaTitle"] = metaTitle
    if metaDescription is not None:
        payload["metaDescription"] = metaDescription
    # if favIconId is not None:
    #     payload["favIconId"] = favIconId
    if defaultLanguage is not None:
        payload["defaultLanguage"] = defaultLanguage
    if defaultTheme is not None:
        payload["defaultTheme"] = defaultTheme
    # if designToken is not None:
    #     payload["designToken"] = designToken
    if designSystemGuid is not None:
        payload["designSystemGuid"] = designSystemGuid
    # if enableAccessibilityWidget is not None:
    #     payload["enableAccessibilityWidget"] = enableAccessibilityWidget
    return await _call_upstream(tool_name="appsetting_update", payload=payload)


@mcp.tool()
async def update_app_default_page(
    guid: str,
    guestPageId: str | None = None,
    userPageId: str | None = None,
    guestLayoutId: str | None = None,
    userLayoutId: str | None = None,
    loginType: LoginType | None = None,
):
    """
    Set an application's default pages and layouts.

    Wire the landing experience for guests vs. authenticated users. Resolve the
    page/layout GUIDs from component-catalog-server before calling this.

    Parameters:
      - guid (required): App GUID.
      - guestPageId (optional): Default page GUID for guests.
      - userPageId (optional): Default page GUID for authenticated users.
      - guestLayoutId (optional): Default layout GUID for guests.
      - userLayoutId (optional): Default layout GUID for authenticated users.
      - loginType (optional): 0=Sso, 1=Pass, 2=SsoAndPass, 3=Otp, 4=TwoStep.

    Returns:
      {"success": true, "data": {...}}
      {"success": false, "error": "..."}
    """
    payload: dict = {"guid": guid}
    if guestPageId is not None:
        payload["guestPageId"] = guestPageId
    if userPageId is not None:
        payload["userPageId"] = userPageId
    if guestLayoutId is not None:
        payload["guestLayoutId"] = guestLayoutId
    if userLayoutId is not None:
        payload["userLayoutId"] = userLayoutId
    if loginType is not None:
        payload["loginType"] = loginType
    return await _call_upstream(
        tool_name="appdefaultpage_update", payload=payload
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
