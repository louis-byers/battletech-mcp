"""Search and lookup tools — full-text search, page retrieval, and autocomplete."""

import json
from typing import Annotated, Literal

from mcp.server.fastmcp import Context
from mcp.types import ToolAnnotations
from pydantic import Field

from sarna_mcp.api.types import PageCategory
from sarna_mcp.server import mcp
from sarna_mcp.utils.formatter import (
    ResponseFormat,
    format_page_content,
    format_search_results,
    truncate,
)
from sarna_mcp.utils.html_to_text import strip_html
from sarna_mcp.utils.parser import (
    extract_intro,
    extract_section_headings,
    extract_see_also,
    wikitext_to_plain,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_SUMMARY_MAX = 3_000  # ~750 tokens
_FULL_MAX = 16_000  # ~4 000 tokens

_READ_ONLY = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    openWorldHint=True,
)

_OUTPUT_FORMAT_FIELD = Field(
    default="markdown",
    description=(
        "'markdown' (default) — human-readable Markdown text. "
        "'json' — structured JSON object, useful for programmatic processing."
    ),
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _category_names(categories: list[PageCategory]) -> list[str]:
    return [
        c.title.replace("_", " ").removeprefix("Category:") for c in categories[:10]
    ]


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


@mcp.tool(annotations=_READ_ONLY)
async def sarna_search(
    query: Annotated[
        str, Field(
            description="Search terms to look up in the Sarna BattleTech wiki.")
    ],
    limit: Annotated[
        int,
        Field(
            default=10,
            ge=1,
            le=50,
            description="Maximum number of results to return (1–50).",
        ),
    ] = 10,
    output_format: Annotated[ResponseFormat,
                             _OUTPUT_FORMAT_FIELD] = "markdown",
    ctx: Context | None = None,
) -> str:
    """Full-text search across 65,000+ Sarna.net BattleTech wiki articles.

    Use this tool to discover relevant articles when you know what you are
    looking for but are unsure of the exact page title. Returns a ranked list
    of matching articles with a short excerpt from each.

    Prefer `sarna_opensearch` when you want autocomplete-style title matching
    (e.g. "what pages start with 'Atlas'?"). Use this tool when you want
    relevance-ranked results for a concept, event, or description.
    """
    assert ctx is not None
    wiki = ctx.request_context.lifespan_context["wiki"]
    try:
        results = await wiki.search(query, limit=limit)
    except RuntimeError as exc:
        return f"Search failed: {exc}"

    if not results:
        return (
            f"No results found for **{query}**."
            if output_format == "markdown"
            else json.dumps({"query": query, "count": 0, "results": []})
        )

    result_dicts = [
        {
            "title": r.title,
            "snippet": strip_html(r.snippet),
            "wordcount": r.wordcount,
            "pageid": r.pageid,
        }
        for r in results
    ]
    return format_search_results(result_dicts, output_format, query=query)


@mcp.tool(annotations=_READ_ONLY)
async def sarna_get_page(
    title: Annotated[
        str,
        Field(
            description="Exact wiki page title (e.g. 'Atlas', 'Timber Wolf (Mad Cat)', 'Clan Wolf')."
        ),
    ],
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
    output_format: Annotated[ResponseFormat,
                             _OUTPUT_FORMAT_FIELD] = "markdown",
    ctx: Context | None = None,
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

    Set `output_format='json'` to receive a structured JSON object instead of
    Markdown — useful when you need to process the data programmatically.

    If the page title is uncertain, run `sarna_search` or `sarna_opensearch`
    first to confirm the exact title.
    """
    assert ctx is not None
    wiki = ctx.request_context.lifespan_context["wiki"]
    try:
        article = await wiki.get_article(title)
    except RuntimeError as exc:
        return (
            f"Could not retrieve page **{title}**: {exc}\n\n"
            f"Try `sarna_opensearch` or `sarna_search` to find the correct title."
        )

    wikitext = article.wikitext
    categories = _category_names(article.categories)
    see_also = extract_see_also(wikitext)

    if format == "sections":
        headings = extract_section_headings(wikitext)
        if output_format == "json":
            return json.dumps(
                {
                    "title": article.title,
                    "categories": categories,
                    "sections": [{"level": lvl, "title": t} for lvl, t in headings],
                    "see_also": see_also[:8],
                },
                ensure_ascii=False,
                indent=2,
            )
        if not headings:
            return f"# {article.title}\n\n*(No sections found — this article has no headings.)*"
        lines = [f"# {article.title} — Sections\n"]
        if categories:
            lines.append(f"**Categories:** {', '.join(categories)}\n")
        for level, heading_title in headings:
            indent = "  " * (level - 2)
            lines.append(f"{indent}- {heading_title}")
        if see_also:
            lines.append(f"\n---\n**See Also:** {' · '.join(see_also[:8])}")
        return "\n".join(lines)

    if format == "summary":
        intro = extract_intro(wikitext) or wikitext_to_plain(wikitext)
        body, truncated = truncate(intro, _SUMMARY_MAX)
        return format_page_content(
            article.title,
            body,
            categories,
            output_format,
            truncated=truncated,
            see_also=see_also,
        )

    # format == "full"
    plain = wikitext_to_plain(wikitext)
    body, truncated = truncate(plain, _FULL_MAX)
    return format_page_content(
        article.title,
        body,
        categories,
        output_format,
        truncated=truncated,
        see_also=see_also,
    )


@mcp.tool(annotations=_READ_ONLY)
async def sarna_opensearch(
    query: Annotated[str, Field(description="Partial or full page title to look up.")],
    limit: Annotated[
        int,
        Field(
            default=10,
            ge=1,
            le=20,
            description="Maximum number of title suggestions to return (1–20).",
        ),
    ] = 10,
    output_format: Annotated[ResponseFormat,
                             _OUTPUT_FORMAT_FIELD] = "markdown",
    ctx: Context | None = None,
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
    assert ctx is not None
    wiki = ctx.request_context.lifespan_context["wiki"]
    try:
        titles = await wiki.opensearch(query, limit=limit)
    except RuntimeError as exc:
        return f"Opensearch failed: {exc}"

    if not titles:
        if output_format == "json":
            return json.dumps({"query": query, "titles": []}, ensure_ascii=False)
        return f"No pages found matching **{query}**."

    if output_format == "json":
        return json.dumps(
            {"query": query, "count": len(titles), "titles": titles},
            ensure_ascii=False,
            indent=2,
        )

    lines = [f'## Pages matching "{query}"\n']
    for t in titles:
        lines.append(f"- {t}")
    return "\n".join(lines)
