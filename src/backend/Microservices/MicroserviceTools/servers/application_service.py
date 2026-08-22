"""ApplicationService Designer MCP composition root.

Mount: /application-service/mcp
"""
from mcp.server.fastmcp import FastMCP

import settings
from features.application_service.bindings import (
    READ_TOOLS as BINDING_READ_TOOLS,
    WRITE_TOOLS as BINDING_WRITE_TOOLS,
)
from features.application_service.dto import (
    READ_TOOLS as DTO_READ_TOOLS,
    WRITE_TOOLS as DTO_WRITE_TOOLS,
)
from features.application_service.element_registry import READ_TOOLS as ELEMENT_TYPE_TOOLS
from features.application_service.enumerations import (
    READ_TOOLS as ENUM_READ_TOOLS,
    WRITE_TOOLS as ENUM_WRITE_TOOLS,
)
from features.application_service.graph import (
    READ_TOOLS as GRAPH_READ_TOOLS,
    WRITE_TOOLS as GRAPH_WRITE_TOOLS,
)
from features.application_service.lifecycle import (
    READ_TOOLS as LIFECYCLE_READ_TOOLS,
    WRITE_TOOLS as LIFECYCLE_WRITE_TOOLS,
)
from features.application_service.system_calls import WRITE_TOOLS as SYSTEM_CALL_TOOLS
from features.application_service.system_catalog import READ_TOOLS as SYSTEM_CATALOG_TOOLS
from features.application_service.value_orchestration import (
    READ_TOOLS as VALUE_ORCHESTRATION_READ_TOOLS,
    WRITE_TOOLS as VALUE_ORCHESTRATION_WRITE_TOOLS,
)

READ_TOOLS = (
    *LIFECYCLE_READ_TOOLS,
    *SYSTEM_CATALOG_TOOLS,
    *ENUM_READ_TOOLS,
    *ELEMENT_TYPE_TOOLS,
    *GRAPH_READ_TOOLS,
    *BINDING_READ_TOOLS,
    *VALUE_ORCHESTRATION_READ_TOOLS,
    *DTO_READ_TOOLS,
)
WRITE_TOOLS = (
    *LIFECYCLE_WRITE_TOOLS,
    *ENUM_WRITE_TOOLS,
    *GRAPH_WRITE_TOOLS,
    *BINDING_WRITE_TOOLS,
    *VALUE_ORCHESTRATION_WRITE_TOOLS,
    *DTO_WRITE_TOOLS,
    *SYSTEM_CALL_TOOLS,
)

mcp = FastMCP(
    settings.APPLICATION_SERVICE_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

for tool in (*READ_TOOLS, *WRITE_TOOLS):
    mcp.tool()(tool)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
