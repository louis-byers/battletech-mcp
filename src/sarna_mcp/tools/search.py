"""Search and lookup tools — full-text search, page retrieval, and autocomplete."""

import re
from typing import Annotated, Literal

from mcp.types import ToolAnnotations
from pydantic import Field

from sarna_mcp.api.client import MediaWikiClient
from sarna_mcp.server import mcp
from sarna_mcp.utils.parser import (
    extract_intro,
    extract_section_headings,
    wikitext_to_plain,
)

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

_SUMMARY_MAX = 3_000   # ~750 tokens
_FULL_MAX = 16_000     # ~4 000 tokens
_TRUNCATION_NOTE = (
    "\n\n---\n*[Content truncated. Use `sarna_get_page` with "
    "`format='sections'` to see available sections, then request a specific one.]*"
)
_READ_ONLY = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    openWorldHint=True,
)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _category_line(categories: list) -> str:
    if not categories:
        return ""
    titles = [c.title.replace("_", " ") for c in categories[:8]]
    return f"**Categories:** {', '.join(titles)}\n\n"


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@mcp.tool(annotations=_READ_ONLY)
async def sarna_search(
    query: Annotated[str, Field(description="Search terms to look up in the Sarna BattleTech wiki.")],
    limit: Annotated[int, Field(default=10, ge=1, le=50, description="Maximum number of results to return (1–50).")] = 10,
) -> str:
    """Full-text search across 65,000+ Sarna.net BattleTech wiki articles.

    Use this tool to discover relevant articles when you know what you are
    looking for but are unsure of the exact page title. Returns a ranked list
    of matching articles with a short excerpt from each.

    Prefer `sarna_opensearch` when you want autocomplete-style title matching
    (e.g. "what pages start with 'Atlas'?"). Use this tool when you want
    relevance-ranked results for a concept, event, or description.
    """
    client = _get_client()
    try:
        results = await client.search(query, limit=limit)
    except RuntimeError as exc:
        return f"Search failed: {exc}"

    if not results:
        return f"No results found for **{query}**."

    lines = [f'## Search results for "{query}"\n']
    for i, r in enumerate(results, 1):
        # Strip HTML tags from the snippet (MediaWiki returns <span> highlights)
        snippet = re.sub(r"<[^>]+>", "", r.snippet).strip()
        lines.append(f"**{i}. {r.title}**")
        if snippet:
            lines.append(f"  {snippet}")
        lines.append(f"  *{r.wordcount:,} words · page ID {r.pageid}*\n")

    return "\n".join(lines)


@mcp.tool(annotations=_READ_ONLY)
async def sarna_get_page(
    title: Annotated[str, Field(description="Exact wiki page title (e.g. 'Atlas', 'Timber Wolf (Mad Cat)', 'Clan Wolf').")],
    format: Annotated[
        Literal["summary", "full", "sections"],
        Field(
            default="summary",
            description=(
                "'summary' — intro paragraphs only (~750 tokens, fastest). "
                "'full' — entire article as plain text, truncated at ~4 000 tokens. "
                "'sections' — table of contents only, useful before requesting specific sections."
            ),
        ),
    ] = "summary",
) -> str:
    """Retrieve a Sarna.net BattleTech wiki article.

    Use `format='summary'` (default) for a quick overview — the intro
    section, categories, and key facts. This is the right first call when
    you land on an article.

    Use `format='sections'` to see the table of contents before requesting
    the full article, so you can decide whether you need all of it.

    Use `format='full'` when you need the complete article text. Long articles
    are truncated at ~4 000 tokens; use the sections list to identify which
    part you really need.

    If the page title is uncertain, run `sarna_search` or `sarna_opensearch`
    first to confirm the exact title.
    """
    client = _get_client()
    try:
        article = await client.get_article(title)
    except RuntimeError as exc:
        return (
            f"Could not retrieve page **{title}**: {exc}\n\n"
            f"Try `sarna_opensearch` or `sarna_search` to find the correct title."
        )

    wikitext = article.wikitext
    cat_line = _category_line(article.categories)

    if format == "sections":
        headings = extract_section_headings(wikitext)
        if not headings:
            return f"# {article.title}\n\n{cat_line}*(No sections found — this article has no headings.)*"

        lines = [f"# {article.title} — Sections\n", cat_line]
        # Build an indented outline
        for level, heading_title in headings:
            indent = "  " * (level - 2)
            lines.append(f"{indent}- {heading_title}")
        return "\n".join(lines)

    if format == "summary":
        intro = extract_intro(wikitext)
        if not intro:
            # Fall back to first 3000 chars of full plain text
            intro = wikitext_to_plain(wikitext)[:_SUMMARY_MAX]
        text = intro[:_SUMMARY_MAX]
        truncated = len(intro) > _SUMMARY_MAX
        body = f"# {article.title}\n\n{cat_line}{text}"
        if truncated:
            body += _TRUNCATION_NOTE
        return body

    # format == "full"
    plain = wikitext_to_plain(wikitext)
    truncated = len(plain) > _FULL_MAX
    body = f"# {article.title}\n\n{cat_line}{plain[:_FULL_MAX]}"
    if truncated:
        body += _TRUNCATION_NOTE
    return body


@mcp.tool(annotations=_READ_ONLY)
async def sarna_opensearch(
    query: Annotated[str, Field(description="Partial or full page title to look up.")],
    limit: Annotated[int, Field(default=10, ge=1, le=20, description="Maximum number of title suggestions to return (1–20).")] = 10,
) -> str:
    """Autocomplete-style title search on the Sarna BattleTech wiki.

    Use this tool when you have a partial or uncertain page title and want to
    see which exact titles exist. For example, searching "Atlas" returns
    "Atlas", "Atlas II", "Atlas III", "Atlas (system)", etc.

    This is faster than `sarna_search` because it only matches titles (not
    article bodies). Prefer it for "does this page exist?" and
    "what is the correct title?" questions. Use `sarna_search` when you
    want relevance-ranked results across article content.
    """
    client = _get_client()
    try:
        titles = await client.opensearch(query, limit=limit)
    except RuntimeError as exc:
        return f"Opensearch failed: {exc}"

    if not titles:
        return f"No pages found matching **{query}**."

    lines = [f'## Pages matching "{query}"\n']
    for t in titles:
        lines.append(f"- {t}")
    return "\n".join(lines)
