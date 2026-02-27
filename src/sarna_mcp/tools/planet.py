"""Planet / star-system tools."""

from typing import Annotated

from mcp.types import ToolAnnotations
from pydantic import Field

from sarna_mcp.api.client import MediaWikiClient
from sarna_mcp.server import mcp
from sarna_mcp.utils.parser import extract_infobox, extract_intro

# ---------------------------------------------------------------------------
# Shared client instance (created lazily on first use)
# ---------------------------------------------------------------------------

_client: MediaWikiClient | None = None


def _get_client() -> MediaWikiClient:
    global _client
    if _client is None:
        _client = MediaWikiClient()
    return _client


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_READ_ONLY = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    openWorldHint=True,
)

# Fields that add noise rather than signal
_SKIP_FIELDS = {"image", "caption", "image_caption", "map", "map_caption"}

# Human-friendly labels for known field names (covers common Sarna conventions)
_FIELD_LABELS: dict[str, str] = {
    "name": "Name",
    "system name": "System Name",
    "X": "X Coordinate",
    "Y": "Y Coordinate",
    "x": "X Coordinate",
    "y": "Y Coordinate",
    "star type": "Star Type",
    "position in system": "Position in System",
    "time to jump point": "Time to Jump Point",
    "recharging station": "Recharging Station",
    "noble ruler": "Noble Ruler",
    "planetary capital": "Planetary Capital",
    "HPG": "HPG Class",
    "HPG class": "HPG Class",
    "owner": "Owner",
    "affiliation": "Affiliation",
    "political affiliation": "Political Affiliation",
    "population": "Population",
    "manufacturing center": "Manufacturing Centers",
    "industries": "Industries",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _resolve_article(client: MediaWikiClient, name: str):
    """Fetch article by exact title; fall back to opensearch on failure."""
    try:
        return await client.get_article(name)
    except RuntimeError:
        pass

    try:
        titles = await client.opensearch(name, limit=5)
    except RuntimeError:
        return None

    for title in titles:
        try:
            return await client.get_article(title)
        except RuntimeError:
            continue

    return None


def _render_infobox(infobox: dict[str, str]) -> list[str]:
    """Render all non-empty infobox fields as Markdown label/value lines."""
    lines: list[str] = []
    for field, value in infobox.items():
        if not value or field.lower() in {f.lower() for f in _SKIP_FIELDS}:
            continue
        label = _FIELD_LABELS.get(field, field.replace("_", " ").title())
        lines.append(f"**{label}:** {value}")
    return lines


# ---------------------------------------------------------------------------
# Tool
# ---------------------------------------------------------------------------

@mcp.tool(annotations=_READ_ONLY)
async def sarna_get_planet(
    name: Annotated[
        str,
        Field(description=(
            "Planet or star-system name to look up (e.g. 'Terra', 'Sarna', "
            "'Hesperus II', 'Luthien'). Partial names are accepted."
        )),
    ],
) -> str:
    """Return structured data for a BattleTech planet/star-system from Sarna.net.

    Extracts the planet infobox and returns available data: system name,
    coordinates (X/Y), star type, political affiliation, population,
    HPG class, manufacturing centers, and an overview.

    Falls back to a plain article summary if no infobox is found.
    Use `sarna_search` or `sarna_opensearch` to confirm the exact title
    if results are unexpected.
    """
    client = _get_client()
    article = await _resolve_article(client, name)

    if article is None:
        return (
            f"Could not find a planet/system article for **{name}**.\n\n"
            "Try `sarna_search` or `sarna_opensearch` to discover the correct title."
        )

    # Auto-detect the planet infobox (template name varies on Sarna)
    infobox = extract_infobox(article.wikitext)

    lines: list[str] = [f"# {article.title}\n"]

    if infobox:
        infobox_lines = _render_infobox(infobox)
        lines.extend(infobox_lines)
    else:
        lines.append("*(No infobox found for this article.)*")

    intro = extract_intro(article.wikitext)
    if intro:
        lines.append("\n## Overview")
        lines.append(intro[:2_000])

    return "\n".join(lines)
