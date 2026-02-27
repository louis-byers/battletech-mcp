"""Strip HTML tags and convert rendered wiki HTML to readable plain text."""

import re

# Collapse runs of whitespace / blank lines produced after tag removal.
_BLANK_LINES = re.compile(r"\n{3,}")
_INLINE_TAGS = re.compile(r"<(?:br|hr)\s*/?>", re.IGNORECASE)
_ALL_TAGS = re.compile(r"<[^>]+>")


def html_to_text(html: str) -> str:
    """Very lightweight HTML-to-text conversion (no external deps)."""
    text = _INLINE_TAGS.sub("\n", html)
    text = _ALL_TAGS.sub("", text)
    text = _BLANK_LINES.sub("\n\n", text)
    return text.strip()
