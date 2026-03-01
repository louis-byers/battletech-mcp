"""Wikitext / infobox parsing using mwparserfromhell."""

import re

import mwparserfromhell
from mwparserfromhell.nodes import Heading, Template

# Matches numeric reference citations like [1], [2]
_REF_RE = re.compile(r"\[\d+\]")
# Matches == See also == headings (any number of = signs, any case)
_SEE_ALSO_RE = re.compile(r"={2,}\s*[Ss]ee\s+[Aa]lso\s*={2,}")
# Matches the start of any next heading after see-also
_NEXT_HEADING_RE = re.compile(r"={2,}[^=]")
# Matches [[Page Title]] or [[Page Title|Display Text]] or [[Page Title#anchor|...]]
_WIKILINK_RE = re.compile(r"\[\[([^\[\]|#]+?)(?:[|#][^\[\]]+)?\]\]")
# Matches <ref>...</ref> and self-closing <ref ... /> tags
_REF_TAG_RE = re.compile(r"<ref[^>]*>.*?</ref>", re.DOTALL | re.IGNORECASE)
_REF_SELF_RE = re.compile(r"<ref[^/]*/\s*>", re.IGNORECASE)
# Matches remaining HTML tags after ref stripping
_HTML_TAG_RE = re.compile(r"<[^>]+>")


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _clean_infobox_value(raw: str) -> str:
    """Strip <ref> tags, remaining HTML, and wiki markup from an infobox value.

    Works on raw wikitext strings (i.e. the str() of a mwparserfromhell param
    value before any strip_code processing).
    """
    # 1. Remove <ref>...</ref> blocks (may span multiple lines)
    raw = _REF_TAG_RE.sub("", raw)
    # 2. Remove self-closing <ref ... />
    raw = _REF_SELF_RE.sub("", raw)
    # 3. Strip remaining HTML tags (e.g. <br>, <nowiki>, etc.)
    raw = _HTML_TAG_RE.sub("", raw)
    # 4. Use mwparserfromhell to strip wiki markup (links, templates, etc.)
    wikicode = mwparserfromhell.parse(raw)
    text = wikicode.strip_code()
    # 5. Collapse excess whitespace but keep newlines (armament lists use them)
    text = re.sub(r" {2,}", " ", text)
    return text.strip()


def _clean(text: str) -> str:
    """Remove reference noise and collapse excess blank lines."""
    text = _REF_RE.sub("", text)
    text = re.sub(r" {2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _template_to_dict(template: Template) -> dict[str, str]:
    """Convert a mwparserfromhell Template to a clean {name: value} dict."""
    return {
        str(param.name).strip(): _clean_infobox_value(str(param.value))
        for param in template.params
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def extract_infobox(wikitext: str, template_name: str | None = None) -> dict[str, str]:
    """Return a flat {field: value} dict from the first matching infobox template.

    If *template_name* is given, the template is matched case-insensitively by
    exact name.  If *template_name* is ``None``, the first template whose name
    contains the string ``"infobox"`` (case-insensitive) is used.

    Values are cleaned: ``<ref>`` tags, remaining HTML, and wikitext markup
    (links, templates) are all stripped so the returned strings are plain text.

    Returns an empty dict when no matching template is found.
    """
    wikicode = mwparserfromhell.parse(wikitext)

    if template_name is not None:
        # Exact case-insensitive match
        for template in wikicode.filter_templates():
            if str(template.name).strip().lower() == template_name.lower():
                return _template_to_dict(template)
        return {}

    # Auto-detect: first template whose name contains "infobox"
    for template in wikicode.filter_templates():
        if "infobox" in str(template.name).strip().lower():
            return _template_to_dict(template)

    return {}


def extract_sections(wikitext: str) -> list[dict]:
    """Return a list of section dicts: ``{"level": int, "title": str, "content": str}``.

    Level 0 is the intro section (before any heading).  Level 2 corresponds to
    ``== Section ==``, level 3 to ``=== Sub ===``, etc.

    Empty sections (no content after cleaning) are omitted.
    """
    wikicode = mwparserfromhell.parse(wikitext)
    sections: list[dict] = []
    current_level = 0
    current_title = "Introduction"
    content_parts: list[str] = []

    def _flush() -> None:
        content = _clean("".join(content_parts))
        if content:
            sections.append(
                {
                    "level": current_level,
                    "title": current_title,
                    "content": content,
                }
            )
        content_parts.clear()

    for node in wikicode.nodes:
        if isinstance(node, Heading):
            _flush()
            current_level = node.level
            current_title = node.title.strip_code().strip()
        else:
            piece = mwparserfromhell.parse(str(node)).strip_code()
            content_parts.append(piece)

    _flush()
    return sections


def extract_plain_text(wikitext: str) -> str:
    """Strip all wiki markup and return plain text."""
    wikicode = mwparserfromhell.parse(wikitext)
    return wikicode.strip_code().strip()


def extract_intro(wikitext: str) -> str:
    """Return clean plain text of the intro section (before the first ==Heading==).

    Templates (infoboxes, navboxes) and references are stripped.
    """
    wikicode = mwparserfromhell.parse(wikitext)
    parts: list[str] = []
    for node in wikicode.nodes:
        if isinstance(node, Heading):
            break
        piece = mwparserfromhell.parse(str(node)).strip_code()
        parts.append(piece)
    return _clean("".join(parts))


def wikitext_to_plain(wikitext: str) -> str:
    """Convert wikitext to clean text, rendering headings as Markdown (##, ###, …).

    Infobox templates, image syntax, and references are stripped.
    Regular prose and wikilink display text are preserved.
    """
    wikicode = mwparserfromhell.parse(wikitext)
    parts: list[str] = []
    for node in wikicode.nodes:
        if isinstance(node, Heading):
            title = node.title.strip_code().strip()
            parts.append(f"\n{'#' * node.level} {title}\n")
        else:
            piece = mwparserfromhell.parse(str(node)).strip_code()
            parts.append(piece)
    return _clean("".join(parts))


def extract_section_headings(wikitext: str) -> list[tuple[int, str]]:
    """Return a list of (level, title) pairs for all headings in *wikitext*.

    Level 2 corresponds to ``== Section ==``, level 3 to ``=== Sub ===``, etc.
    """
    wikicode = mwparserfromhell.parse(wikitext)
    return [(h.level, h.title.strip_code().strip()) for h in wikicode.filter_headings()]


def extract_see_also(wikitext: str) -> list[str]:
    """Return a list of page titles linked in the 'See also' section.

    Looks for any ``== See also ==`` heading (case-insensitive, any = depth)
    and returns the display-less target of every ``[[Page Title]]`` wikilink
    in that section.  Returns an empty list when no such section exists.
    """
    m = _SEE_ALSO_RE.search(wikitext)
    if not m:
        return []

    remainder = wikitext[m.end():]
    next_h = _NEXT_HEADING_RE.search(remainder)
    section = remainder[: next_h.start()] if next_h else remainder

    return [link.group(1).strip() for link in _WIKILINK_RE.finditer(section)]
