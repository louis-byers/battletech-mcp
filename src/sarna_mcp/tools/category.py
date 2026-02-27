"""Category browsing tools."""

import json
from typing import Annotated, Optional

from mcp.types import ToolAnnotations
from pydantic import Field

from sarna_mcp.api.client import MediaWikiClient
from sarna_mcp.server import mcp
from sarna_mcp.utils.formatter import ResponseFormat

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

_KEY_CATEGORIES = (
    "Key categories: BattleMechs, Planets, Characters, Factions, Weapons, "
    "Combat Vehicles, DropShip classes, WarShip classes, Technology, Military Commands"
)

_OUTPUT_FORMAT_FIELD = Field(
    default="markdown",
    description=(
        "'markdown' (default) — human-readable Markdown list. "
        "'json' — structured JSON object."
    ),
)


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@mcp.tool(annotations=_READ_ONLY)
async def sarna_list_category(
    category: Annotated[
        str,
        Field(description='Category name without "Category:" prefix (e.g. "BattleMechs", "Planets").'),
    ],
    limit: Annotated[
        int,
        Field(default=20, ge=1, le=100, description="Number of pages to return (1–100)."),
    ] = 20,
    continue_from: Annotated[
        Optional[str],
        Field(default=None, description="Pagination token from a previous call's `next_continue` value."),
    ] = None,
    output_format: Annotated[ResponseFormat, _OUTPUT_FORMAT_FIELD] = "markdown",
) -> str:
    """List pages belonging to a Sarna wiki category.

    Some categories are very large (e.g. Planets has 2000+ entries) — use
    the `limit` parameter to control page size and the returned
    `next_continue` token to page through results incrementally.

    Key categories: BattleMechs, Planets, Characters, Factions, Weapons,
    Combat Vehicles, DropShip classes, WarShip classes, Technology, Military Commands
    """
    client = _get_client()
    try:
        result = await client.get_category_members(
            category=category,
            limit=limit,
            continue_from=continue_from,
            cmtype="page",
        )
    except RuntimeError as exc:
        return f"Could not list category **{category}**: {exc}"

    if not result.members:
        if output_format == "json":
            return json.dumps({"category": category, "members": [], "next_continue": None})
        return f"No pages found in category **{category}**."

    titles = [m.title for m in result.members]

    if output_format == "json":
        return json.dumps(
            {
                "category": category,
                "count": len(titles),
                "members": titles,
                "next_continue": result.continue_from,
            },
            ensure_ascii=False,
            indent=2,
        )

    lines = [f"## Category: {category}\n"]
    for t in titles:
        lines.append(f"- {t}")
    lines.append("")
    if result.continue_from:
        lines.append("**has_more:** true")
        lines.append(f"**next_continue:** `{result.continue_from}`")
    else:
        lines.append("**has_more:** false")
    return "\n".join(lines)


@mcp.tool(annotations=_READ_ONLY)
async def sarna_get_subcategories(
    category: Annotated[
        str,
        Field(description='Category name without "Category:" prefix (e.g. "BattleMechs", "Planets").'),
    ],
    output_format: Annotated[ResponseFormat, _OUTPUT_FORMAT_FIELD] = "markdown",
) -> str:
    """List the immediate subcategories of a Sarna wiki category.

    Returns subcategory names without the "Category:" prefix. Use this to
    explore the wiki's category tree before browsing a specific branch with
    `sarna_list_category`.

    Key categories: BattleMechs, Planets, Characters, Factions, Weapons,
    Combat Vehicles, DropShip classes, WarShip classes, Technology, Military Commands
    """
    client = _get_client()
    try:
        result = await client.get_category_members(
            category=category,
            limit=100,
            cmtype="subcat",
        )
    except RuntimeError as exc:
        return f"Could not get subcategories of **{category}**: {exc}"

    subcats = [m.title.removeprefix("Category:") for m in result.members]

    if not subcats:
        if output_format == "json":
            return json.dumps({"category": category, "subcategories": []})
        return f"No subcategories found under **{category}**."

    if output_format == "json":
        return json.dumps(
            {"category": category, "count": len(subcats), "subcategories": subcats},
            ensure_ascii=False,
            indent=2,
        )

    lines = [f"## Subcategories of: {category}\n"]
    for name in subcats:
        lines.append(f"- {name}")
    return "\n".join(lines)


@mcp.tool(annotations=_READ_ONLY)
async def sarna_page_categories(
    title: Annotated[
        str,
        Field(description="Exact wiki page title (e.g. 'Atlas', 'Timber Wolf (Mad Cat)', 'Clan Wolf')."),
    ],
    output_format: Annotated[ResponseFormat, _OUTPUT_FORMAT_FIELD] = "markdown",
) -> str:
    """List all categories a Sarna wiki page belongs to.

    Returns category names without the "Category:" prefix. Useful for
    discovering which category branches an article lives in, and for
    finding related pages via `sarna_list_category`.

    Key categories: BattleMechs, Planets, Characters, Factions, Weapons,
    Combat Vehicles, DropShip classes, WarShip classes, Technology, Military Commands
    """
    client = _get_client()
    try:
        page = await client.get_page_properties(title, props=["categories"])
    except RuntimeError as exc:
        return (
            f"Could not retrieve categories for **{title}**: {exc}\n\n"
            "Try `sarna_opensearch` or `sarna_search` to confirm the exact title."
        )

    raw_cats: list[dict] = page.get("categories", [])
    if not raw_cats:
        if output_format == "json":
            return json.dumps({"page": title, "categories": []})
        return f"Page **{title}** has no visible categories."

    cat_names = [c["title"].removeprefix("Category:") for c in raw_cats]

    if output_format == "json":
        return json.dumps(
            {"page": title, "count": len(cat_names), "categories": cat_names},
            ensure_ascii=False,
            indent=2,
        )

    lines = [f"## Categories for: {title}\n"]
    for name in cat_names:
        lines.append(f"- {name}")
    return "\n".join(lines)
