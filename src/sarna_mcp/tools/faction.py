"""Faction tools."""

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

_SKIP_FIELDS = {"image", "caption", "image_caption", "flag", "logo", "map"}

# Human-friendly labels for common faction infobox fields
_FIELD_LABELS: dict[str, str] = {
    "name": "Name",
    "full name": "Full Name",
    "founding": "Founded",
    "founded": "Founded",
    "dissolution": "Dissolved",
    "dissolved": "Dissolved",
    "capital": "Capital World",
    "capital world": "Capital World",
    "ruler": "Ruler / Leader",
    "leader": "Leader",
    "ruling family": "Ruling Family",
    "state title": "State Title",
    "government type": "Government Type",
    "government": "Government",
    "military": "Military Branch",
    "military branch": "Military Branch",
    "armed forces": "Armed Forces",
    "intelligence agency": "Intelligence Agency",
    "currency": "Currency",
    "population": "Population",
    "language": "Language",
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
async def sarna_get_faction(
    name: Annotated[
        str,
        Field(description=(
            "Faction or state name to look up (e.g. 'Lyran Commonwealth', "
            "'Clan Wolf', 'Federated Suns', 'Free Worlds League'). "
            "Partial names are accepted."
        )),
    ],
) -> str:
    """Return structured data for a BattleTech faction or state from Sarna.net.

    Extracts the faction infobox and returns available data: founding year,
    capital world, state title, ruler/leader, military branch, and a brief
    overview.

    Falls back to a plain article summary if no infobox is found.
    Use `sarna_search` or `sarna_opensearch` to confirm the exact title
    if results are unexpected.
    """
    client = _get_client()
    article = await _resolve_article(client, name)

    if article is None:
        return (
            f"Could not find a faction article for **{name}**.\n\n"
            "Try `sarna_search` or `sarna_opensearch` to discover the correct title."
        )

    # Auto-detect the faction infobox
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
