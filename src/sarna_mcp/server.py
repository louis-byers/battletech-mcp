"""FastMCP server instance and tool registration."""

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from mcp.server.fastmcp import FastMCP

from sarna_mcp.api.client import MediaWikiClient

logger = logging.getLogger(__name__)


@asynccontextmanager
async def _lifespan(app: FastMCP) -> AsyncIterator[dict]:
    """Manage the shared MediaWiki HTTP client for the server's lifetime."""
    logger.info("sarna_mcp starting — opening MediaWiki client")
    async with MediaWikiClient() as wiki_client:
        logger.info("MediaWiki client ready")
        yield {"wiki": wiki_client}
    logger.info("sarna_mcp shutting down — MediaWiki client closed")


mcp = FastMCP("sarna_mcp", lifespan=_lifespan)


# Import tool modules so their @mcp.tool() decorators fire and register each tool.
from sarna_mcp.tools import category  # noqa: E402, F401
from sarna_mcp.tools import character  # noqa: E402, F401
from sarna_mcp.tools import faction  # noqa: E402, F401
from sarna_mcp.tools import mech  # noqa: E402, F401
from sarna_mcp.tools import planet  # noqa: E402, F401
from sarna_mcp.tools import search  # noqa: E402, F401

# This list is not used directly, but it ensures that the imported tool modules are not optimized away by linters or IDEs.
_items = [category, character, faction, mech, planet, search]
