"""EntityDesigner MCP composition root.

Mount: /entity/mcp
"""
from mcp.server.fastmcp import FastMCP

import settings
from features.entity.contracts import (
    EntityKind,
    HaveHistoryLog,
    HaveOperationLog,
    LimitationType,
    PropertyType,
    StandardType,
)
from features.entity.entities import (
    TOOLS as ENTITY_TOOLS,
    create_entity,
    delete_entity,
    get_entity,
    list_entities,
    update_entity,
)
from features.entity.limitations import (
    TOOLS as LIMITATION_TOOLS,
    create_entity_property_limitation,
    delete_entity_property_limitation,
    get_entity_property_limitation,
    list_available_entity_property_limitations,
    list_entity_property_limitations,
    update_entity_property_limitation,
)
from features.entity.properties import (
    TOOLS as PROPERTY_TOOLS,
    create_entity_property,
    delete_entity_property,
    get_entity_property,
    list_entity_properties,
    update_entity_property,
)

__all__ = (
    "mcp",
    "EntityKind",
    "HaveHistoryLog",
    "HaveOperationLog",
    "LimitationType",
    "PropertyType",
    "StandardType",
    "list_entities",
    "get_entity",
    "create_entity",
    "update_entity",
    "delete_entity",
    "list_entity_properties",
    "get_entity_property",
    "create_entity_property",
    "update_entity_property",
    "delete_entity_property",
    "list_entity_property_limitations",
    "list_available_entity_property_limitations",
    "get_entity_property_limitation",
    "create_entity_property_limitation",
    "update_entity_property_limitation",
    "delete_entity_property_limitation",
)

mcp = FastMCP(
    settings.ENTITY_MCP_DISPLAY_NAME,
    host=settings.HOST,
    port=settings.PORT,
)

for tool in (*ENTITY_TOOLS, *PROPERTY_TOOLS, *LIMITATION_TOOLS):
    mcp.tool()(tool)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
