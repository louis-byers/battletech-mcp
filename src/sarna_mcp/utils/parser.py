"""Wikitext / infobox parsing using mwparserfromhell."""

import re

import mwparserfromhell
from mwparserfromhell.nodes import Heading

_REF_RE = re.compile(r"\[\d+\]")


def extract_infobox(wikitext: str, template_name: str | None = None) -> dict[str, str]:
    """Return a flat {field: value} dict from the first matching infobox template.

    If *template_name* is None the first template found is used.
    """
    wikicode = mwparserfromhell.parse(wikitext)
    for template in wikicode.filter_templates():
        name = template.name.strip()
        if template_name is None or name.lower() == template_name.lower():
            return {
                param.name.strip(): param.value.strip_code().strip()
                for param in template.params
            }
    return {}


def extract_plain_text(wikitext: str) -> str:
    """Strip all wiki markup and return plain text."""
    wikicode = mwparserfromhell.parse(wikitext)
    return wikicode.strip_code().strip()


def _clean(text: str) -> str:
    """Remove reference noise and collapse excess blank lines."""
    text = _REF_RE.sub("", text)
    text = re.sub(r" {2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_intro(wikitext: str) -> str:
    """Return clean plain text of the intro section (before the first ==Heading==).

    Templates (infoboxes, navboxes) and references are stripped.
    """
    wikicode = mwparserfromhell.parse(wikitext)
    parts: list[str] = []
    for node in wikicode.nodes:
        if isinstance(node, Heading):
            break
        # Re-parse each node so strip_code() works on the piece in isolation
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
    return [
        (h.level, h.title.strip_code().strip())
        for h in wikicode.filter_headings()
    ]
