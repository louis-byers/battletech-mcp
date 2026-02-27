"""FastMCP server instance and tool registration."""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("sarna_mcp")

# Import tool modules so their @mcp.tool() decorators fire and register each tool.
from sarna_mcp.tools import search  # noqa: E402, F401
from sarna_mcp.tools import category  # noqa: E402, F401
from sarna_mcp.tools import mech  # noqa: E402, F401
from sarna_mcp.tools import planet  # noqa: E402, F401
from sarna_mcp.tools import faction  # noqa: E402, F401
from sarna_mcp.tools import character  # noqa: E402, F401
