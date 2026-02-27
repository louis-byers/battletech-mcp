"""FastMCP server instance and tool registration."""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("sarna_mcp")

# Tool modules are imported here once implemented; they register themselves
# by decorating functions with @mcp.tool().
# from sarna_mcp.tools import search, category, mech, planet, faction, character
