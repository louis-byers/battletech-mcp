"""Character tools."""

from typing import Annotated

from mcp.types import ToolAnnotations
from pydantic import Field

from sarna_mcp.api.client import MediaWikiClient
from sarna_mcp.server import mcp
from sarna_mcp.utils.formatter import ResponseFormat, format_structured_data
from sarna_mcp.utils.parser import extract_infobox, extract_intro, extract_see_also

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

_SKIP_FIELDS = frozenset({"image", "caption", "image_caption"})

# Human-friendly labels for common character infobox fields
_FIELD_LABELS: dict[str, str] = {
    "name": "Name",
    "full name": "Full Name",
    "affiliation": "Affiliation",
    "rank": "Rank",
    "title": "Title / Rank",
    "born": "Born",
    "died": "Died",
    "birth": "Born",
    "death": "Died",
    "birth year": "Born",
    "death year": "Died",
    "spouse": "Spouse",
    "children": "Children",
    "parents": "Parents",
    "siblings": "Siblings",
    "profession": "Profession",
    "position": "Position",
    "unit": "Unit / Command",
    "associated unit": "Associated Unit",
    "mech": "BattleMech",
}

_OUTPUT_FORMAT_FIELD = Field(
    default="markdown",
    description=(
        "'markdown' (default) — human-readable Markdown text. "
        "'json' — structured JSON with all infobox fields."
    ),
)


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


# ---------------------------------------------------------------------------
# Tool
# ---------------------------------------------------------------------------

@mcp.tool(annotations=_READ_ONLY)
async def sarna_get_character(
    name: Annotated[
        str,
        Field(description=(
            "Character name to look up (e.g. 'Hanse Davion', 'Natasha Kerensky', "
            "'Aleksandr Kerensky'). Full names work best; partial names trigger "
            "an opensearch fallback."
        )),
    ],
    output_format: Annotated[ResponseFormat, _OUTPUT_FORMAT_FIELD] = "markdown",
) -> str:
    """Return structured data for a BattleTech character from Sarna.net.

    Extracts the character infobox and returns available data: affiliation,
    rank/title, birth and death years, associated units, and a brief bio
    overview.

    Falls back to a plain article summary if no infobox is found.
    Set `output_format='json'` for structured JSON output.
    Use `sarna_search` or `sarna_opensearch` to confirm the exact title
    if results are unexpected.
    """
    client = _get_client()
    article = await _resolve_article(client, name)

    if article is None:
        return (
            f"Could not find a character article for **{name}**.\n\n"
            "Try `sarna_search` or `sarna_opensearch` to discover the correct title."
        )

    infobox = extract_infobox(article.wikitext)
    intro = extract_intro(article.wikitext)
    see_also = extract_see_also(article.wikitext)

    return format_structured_data(
        article.title,
        infobox,
        output_format,
        overview=intro[:2_000] if intro else "",
        see_also=see_also,
        skip_fields=_SKIP_FIELDS,
        field_labels=_FIELD_LABELS,
        overview_section="Biography",
    )
