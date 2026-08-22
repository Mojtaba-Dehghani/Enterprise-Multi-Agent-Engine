"""Component code MCP — read and update custom-code source for one component.

Mount: /component-code/mcp
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

import settings
from core.upstream import call_upstream as _call_upstream

mcp = FastMCP(
    settings.COMPONENT_CODE_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)


@mcp.tool()
async def get_component_code(componentId: str):
    """
    Get the current source code (eventText) of a custom-code component.

    Parameters:
      - componentId (required): Component GUID.

    Read-only. No mutation.
    """
    return await _call_upstream(
        tool_name="componentCode_get",
        payload={"componentId": componentId},
    )


@mcp.tool()
async def update_component_code(componentId: str, eventText: str):
    """
    Replace the source code (eventText) of a custom-code component.

    Parameters:
      - componentId (required): Component GUID.
      - eventText (required): Full component source code.
    """
    return await _call_upstream(
        tool_name="componentCode_update",
        payload={"componentId": componentId, "eventText": eventText},
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
