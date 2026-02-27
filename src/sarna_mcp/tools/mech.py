"""BattleMech-specific tools."""

import re
from typing import Annotated

from mcp.types import ToolAnnotations
from pydantic import Field

from sarna_mcp.api.client import MediaWikiClient
from sarna_mcp.server import mcp
from sarna_mcp.utils.parser import extract_infobox, extract_intro, extract_section_headings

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

# Confirmed InfoBoxBattleMech template name on Sarna
_MECH_INFOBOX = "InfoBoxBattleMech"

# Fields to omit from display (non-informative for an LLM)
_SKIP_FIELDS = {"image", "feet", "comsys", "T&T", "year reference"}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _split_manufacturers(raw: str) -> list[str]:
    """Split a manufacturer field on `----` separators and clean each entry."""
    parts = re.split(r"-{2,}", raw)
    return [p.strip() for p in parts if p.strip()]


def _parse_armament(raw: str) -> list[str]:
    """Convert a bullet-list armament string to a plain list of strings."""
    weapons = []
    for line in raw.splitlines():
        line = line.strip().lstrip("*").strip()
        if line:
            weapons.append(line)
    return weapons


async def _resolve_article(client: MediaWikiClient, name: str):
    """Fetch article by exact title; fall back to opensearch on failure."""
    try:
        return await client.get_article(name)
    except RuntimeError:
        pass

    # Opensearch fallback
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
async def sarna_get_mech(
    name: Annotated[
        str,
        Field(description=(
            "BattleMech name to look up (e.g. 'Atlas', 'Timber Wolf', 'Mad Cat', "
            "'Warhammer'). Partial names and alternate names are accepted — the tool "
            "will try to find the best-matching article."
        )),
    ],
) -> str:
    """Return structured data for a BattleMech from the Sarna.net wiki.

    Extracts the InfoBoxBattleMech infobox and returns: name, tonnage, class,
    tech base, mech type, manufacturer(s), production year, cost, engine,
    speed, armor, heat sinks, battle value, armament, and an overview.

    Falls back to a plain article summary if no infobox is found.
    If the exact page title is uncertain, use `sarna_opensearch` or
    `sarna_search` first to confirm the title.
    """
    client = _get_client()
    article = await _resolve_article(client, name)

    if article is None:
        return (
            f"Could not find a BattleMech article for **{name}**.\n\n"
            "Try `sarna_search` or `sarna_opensearch` to discover the correct title."
        )

    infobox = extract_infobox(article.wikitext, _MECH_INFOBOX)

    if not infobox:
        # Fallback: plain intro summary
        intro = extract_intro(article.wikitext)
        return (
            f"# {article.title}\n\n"
            f"*(No BattleMech infobox found — this may not be a BattleMech article.)*\n\n"
            f"{intro or '*(No overview available.)*'}"
        )

    lines: list[str] = [f"# {article.title}\n"]

    # --- Basic identification ---
    mass = infobox.get("mass", "")
    mech_class = infobox.get("class", "")
    tech_base = infobox.get("Tech Base", "")
    mech_type = infobox.get("mech type", "")
    prod_year = infobox.get("production year", "")
    cost = infobox.get("cost", "")

    spec_parts = []
    if mass:
        spec_parts.append(f"**Tonnage:** {mass} tons")
    if mech_class:
        spec_parts.append(f"**Class:** {mech_class}")
    if tech_base:
        spec_parts.append(f"**Tech Base:** {tech_base}")
    if mech_type:
        spec_parts.append(f"**Type:** {mech_type}")
    if spec_parts:
        lines.append("  |  ".join(spec_parts))

    if prod_year:
        lines.append(f"**Production Year:** {prod_year}")
    if cost:
        lines.append(f"**Cost:** {cost}")

    # --- Manufacturer(s) ---
    raw_manufacturer = infobox.get("manufacturer", "")
    if raw_manufacturer:
        manufacturers = _split_manufacturers(raw_manufacturer)
        if len(manufacturers) == 1:
            lines.append(f"**Manufacturer:** {manufacturers[0]}")
        else:
            lines.append("**Manufacturers:**")
            for m in manufacturers:
                lines.append(f"  - {m}")

    # --- Combat profile ---
    engine = infobox.get("engine", "")
    speed = infobox.get("speed", "")
    armor = infobox.get("armor", "")
    heat_sinks = infobox.get("heat sinks", "")
    bv1 = infobox.get("BV (1.0)", "")
    bv2 = infobox.get("BV (2.0)", "")

    if any([engine, speed, armor, heat_sinks, bv1, bv2]):
        lines.append("\n## Combat Profile")
        if engine:
            lines.append(f"**Engine:** {engine}")
        if speed:
            lines.append(f"**Speed:** {speed}")
        if armor:
            lines.append(f"**Armor:** {armor}")
        if heat_sinks:
            lines.append(f"**Heat Sinks:** {heat_sinks}")
        bv_parts = []
        if bv1:
            bv_parts.append(f"BV 1.0: {bv1}")
        if bv2:
            bv_parts.append(f"BV 2.0: {bv2}")
        if bv_parts:
            lines.append(f"**Battle Value:** {' / '.join(bv_parts)}")

    # --- Armament ---
    raw_armament = infobox.get("armament", "")
    if raw_armament:
        weapons = _parse_armament(raw_armament)
        if weapons:
            lines.append("\n## Armament")
            for w in weapons:
                lines.append(f"- {w}")

    # --- Variants section (just mention if it exists) ---
    headings = extract_section_headings(article.wikitext)
    variant_sections = [t for _, t in headings if "variant" in t.lower()]
    if variant_sections:
        lines.append(f"\n*This article includes a Variants section with additional configurations.*")

    # --- Overview (intro text) ---
    intro = extract_intro(article.wikitext)
    if intro:
        lines.append("\n## Overview")
        lines.append(intro[:2_000])

    return "\n".join(lines)
