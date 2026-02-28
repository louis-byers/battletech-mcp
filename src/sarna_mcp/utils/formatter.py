"""Response formatting helpers — consistent JSON and Markdown output.

All public format_* functions accept a *fmt* argument of type ResponseFormat
("markdown" or "json") and return a plain string suitable for returning from
an MCP tool.

Token estimation uses ~4 chars/token as a rough guide.
"""

from __future__ import annotations

import json
from typing import Any, Literal

# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------

ResponseFormat = Literal["markdown", "json"]

# ---------------------------------------------------------------------------
# Internal constants
# ---------------------------------------------------------------------------

_CHARS_PER_TOKEN = 4  # very rough estimate

_TRUNCATION_NOTE = (
    "\n\n---\n*[Content truncated — request specific sections for more detail.]*"
)

_SEE_ALSO_MAX = 8  # cap how many see-also links we include


# ---------------------------------------------------------------------------
# Token / truncation helpers
# ---------------------------------------------------------------------------


def estimate_tokens(text: str) -> int:
    """Rough token count: one token ≈ 4 characters."""
    return len(text) // _CHARS_PER_TOKEN


def truncate(text: str, max_chars: int) -> tuple[str, bool]:
    """Truncate *text* to *max_chars*.  Returns (text, was_truncated)."""
    if len(text) <= max_chars:
        return text, False
    return text[:max_chars], True


# ---------------------------------------------------------------------------
# See-also helpers
# ---------------------------------------------------------------------------


def _see_also_md(see_also: list[str]) -> str:
    if not see_also:
        return ""
    items = " · ".join(see_also[:_SEE_ALSO_MAX])
    return f"\n\n---\n**See Also:** {items}"


def _see_also_json(see_also: list[str]) -> list[str]:
    return see_also[:_SEE_ALSO_MAX]


# ---------------------------------------------------------------------------
# format_search_results
# ---------------------------------------------------------------------------


def format_search_results(
    results: list[dict[str, Any]],
    fmt: ResponseFormat,
    *,
    query: str = "",
) -> str:
    """Format a list of search-result dicts for tool output.

    Expected dict keys: ``title``, ``snippet`` (plain text), ``wordcount``,
    ``pageid``.  All keys except ``title`` are optional.
    """
    if fmt == "json":
        return json.dumps(
            {"query": query, "count": len(results), "results": results},
            ensure_ascii=False,
            indent=2,
        )

    header = f'## Search results for "{query}"\n' if query else "## Search results\n"
    lines = [header]
    for i, r in enumerate(results, 1):
        lines.append(f"**{i}. {r['title']}**")
        snippet = r.get("snippet", "")
        if snippet:
            lines.append(f"  {snippet}")
        wc = r.get("wordcount", 0)
        pid = r.get("pageid", 0)
        meta = f"  *{wc:,} words · page ID {pid}*" if wc else f"  *page ID {pid}*"
        lines.append(meta + "\n")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# format_page_content
# ---------------------------------------------------------------------------


def format_page_content(
    title: str,
    body: str,
    categories: list[str],
    fmt: ResponseFormat,
    *,
    truncated: bool = False,
    see_also: list[str] = [],
) -> str:
    """Format article body text (plain-text / Markdown) for tool output.

    Args:
        title:      Article title.
        body:       Plain-text or Markdown body content.
        categories: List of category names (without "Category:" prefix).
        fmt:        "markdown" or "json".
        truncated:  Whether the body was truncated.
        see_also:   Page titles from the 'See also' section.
    """
    if fmt == "json":
        return json.dumps(
            {
                "title": title,
                "categories": categories,
                "content": body,
                "truncated": truncated,
                "see_also": _see_also_json(see_also),
            },
            ensure_ascii=False,
            indent=2,
        )

    # Markdown
    cat_line = f"**Categories:** {', '.join(categories)}\n\n" if categories else ""
    text = f"# {title}\n\n{cat_line}{body}"
    if truncated:
        text += _TRUNCATION_NOTE
    text += _see_also_md(see_also)
    return text


# ---------------------------------------------------------------------------
# format_structured_data
# ---------------------------------------------------------------------------


def format_structured_data(
    title: str,
    data: dict[str, str],
    fmt: ResponseFormat,
    *,
    overview: str = "",
    see_also: list[str] = [],
    skip_fields: frozenset[str] = frozenset(),
    field_labels: dict[str, str] = {},
    overview_section: str = "Overview",
) -> str:
    """Format infobox-derived structured data for tool output.

    Args:
        title:            Article title.
        data:             Flat {field: value} infobox dict (raw from extract_infobox).
        fmt:              "markdown" or "json".
        overview:         Plain-text intro/overview paragraph.
        see_also:         Page titles from the 'See also' section.
        skip_fields:      Field names to omit (case-insensitive).
        field_labels:     {raw_field: display_label} mapping.
        overview_section: Heading name for the overview block.
    """
    _skip_lower = {f.lower() for f in skip_fields}

    if fmt == "json":
        clean = {k: v for k, v in data.items() if v and k.lower()
                 not in _skip_lower}
        return json.dumps(
            {
                "title": title,
                "data": clean,
                "overview": overview,
                "see_also": _see_also_json(see_also),
            },
            ensure_ascii=False,
            indent=2,
        )

    # Markdown
    lines: list[str] = [f"# {title}\n"]
    for field, value in data.items():
        if not value or field.lower() in _skip_lower:
            continue
        label = field_labels.get(field, field.replace("_", " ").title())
        lines.append(f"**{label}:** {value}")

    if overview:
        lines.append(f"\n## {overview_section}")
        lines.append(overview)

    lines.append(_see_also_md(see_also))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Misc helpers kept from the original module
# ---------------------------------------------------------------------------


def to_json(data: Any, *, indent: int = 2) -> str:
    return json.dumps(data, ensure_ascii=False, indent=indent)


def to_markdown_list(items: list[str], *, header: str = "") -> str:
    lines = [f"## {header}", ""] if header else []
    lines.extend(f"- {item}" for item in items)
    return "\n".join(lines)
