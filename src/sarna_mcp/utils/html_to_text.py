"""Strip HTML tags and convert rendered wiki HTML to readable plain text."""

from __future__ import annotations

import re
from html.parser import HTMLParser

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Void elements — no closing tag, so don't affect skip depth counter
_VOID_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)

# CSS class substrings that signal content to skip entirely (edit buttons,
# footnote references, navboxes, TOC, image captions, etc.)
_SKIP_CSS = frozenset(
    {
        "mw-editsection",
        "reference",
        "noprint",
        "navbox",
        "toc",
        "reflist",
        "thumbcaption",
        "magnify",
        "mw-cite-backlink",
    }
)

# Tags whose entire subtree is always discarded
_ALWAYS_SKIP_TAGS = frozenset({"script", "style", "noscript"})

# Generic block-level containers (emit a blank line on open)
_BLOCK_OPEN_TAGS = frozenset(
    {
        "div",
        "section",
        "article",
        "blockquote",
        "aside",
        "header",
        "footer",
        "main",
        "figure",
        "figcaption",
    }
)

# Patterns used during post-processing
_REF_NUMBERS = re.compile(r"\[\d+\]")  # stray [1] [23] etc.
_BLANK_LINES = re.compile(r"\n{3,}")
_TRAILING_SPACES = re.compile(r"[ \t]+\n")


# ---------------------------------------------------------------------------
# Markdown table renderer
# ---------------------------------------------------------------------------


def _render_md_table(rows: list[list[str]]) -> str:
    """Convert a 2-D list of cell strings to a Markdown table."""
    if not rows:
        return ""
    # Drop rows where every cell is empty/whitespace (e.g. spurious whitespace-only rows)
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        return ""
    ncols = max(len(r) for r in rows)
    if ncols == 0:
        return ""

    # Pad shorter rows and clean whitespace inside cells
    cleaned = [
        [
            re.sub(r"\s+", " ", cell).strip()
            for cell in (row + [""] * (ncols - len(row)))
        ]
        for row in rows
    ]

    header = "| " + " | ".join(cleaned[0]) + " |"
    sep = "| " + " | ".join("---" for _ in range(ncols)) + " |"
    data_rows = ["| " + " | ".join(row) + " |" for row in cleaned[1:]]

    return "\n".join([header, sep] + data_rows)


# ---------------------------------------------------------------------------
# HTML parser
# ---------------------------------------------------------------------------


class _WikiParser(HTMLParser):
    """Convert MediaWiki-rendered HTML to Markdown-flavoured plain text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._out: list[str] = []
        # Skip counter: when >0 we swallow text and track nesting
        self._skip: int = 0
        # Table state: stacks so nested tables work correctly
        self._table_rows: list[list[list[str]]] = []  # table → rows → cells
        self._cur_row: list[list[str]] = []  # current row's cells
        self._cur_cell: list[list[str]] = []  # current cell text parts

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _in_table(self) -> bool:
        return bool(self._table_rows)

    def _emit(self, text: str) -> None:
        if self._skip:
            return
        if self._in_table():
            self._cur_cell[-1].append(text)
        else:
            self._out.append(text)

    @staticmethod
    def _css_classes(attr_dict: dict[str, str]) -> set[str]:
        return set(attr_dict.get("class", "").split())

    def _should_skip(self, tag: str, attr_dict: dict[str, str]) -> bool:
        if tag in _ALWAYS_SKIP_TAGS:
            return True
        css = self._css_classes(attr_dict)
        return bool(css & _SKIP_CSS)

    # ------------------------------------------------------------------
    # Tag handlers
    # ------------------------------------------------------------------

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_dict = {k: (v or "") for k, v in attrs}

        if self._skip > 0:
            # Inside a skipped region — track nesting for non-void tags
            if tag not in _VOID_TAGS:
                self._skip += 1
            return

        if self._should_skip(tag, attr_dict):
            self._skip = 1
            return

        # ---- Headings ----
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._emit(f"\n\n{'#' * int(tag[1])} ")

        # ---- Paragraphs ----
        elif tag == "p":
            self._emit("\n\n")

        # ---- Lists ----
        elif tag == "ul":
            self._emit("\n")
        elif tag == "li":
            self._emit("\n- ")

        # ---- Inline breaks ----
        elif tag == "br":
            self._emit("\n")
        elif tag == "hr":
            self._emit("\n\n---\n\n")

        # ---- Tables ----
        elif tag == "table":
            self._table_rows.append([])
            self._cur_row.append([])
            self._cur_cell.append([])

        elif tag == "tr":
            # Nothing to do on <tr> open; rows accumulate via </td>
            pass

        elif tag in ("th", "td"):
            if self._in_table():
                # Start a fresh cell accumulator
                self._cur_cell[-1] = []

        # ---- Emphasis ----
        elif tag in ("b", "strong"):
            self._emit("**")
        elif tag in ("i", "em"):
            self._emit("*")

        # ---- Generic block containers ----
        elif tag in _BLOCK_OPEN_TAGS:
            self._emit("\n\n")

    def handle_endtag(self, tag: str) -> None:
        if self._skip > 0:
            self._skip -= 1
            return

        # ---- Headings ----
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._emit("\n")

        # ---- Paragraphs ----
        elif tag == "p":
            self._emit("\n")

        # ---- Lists ----
        elif tag in ("ul", "ol"):
            self._emit("\n")

        # ---- Table cells ----
        elif tag in ("th", "td"):
            if self._in_table():
                cell = "".join(self._cur_cell[-1]).strip()
                self._cur_row[-1].append(cell)
                self._cur_cell[-1] = []

        # ---- Table rows ----
        elif tag == "tr":
            if self._in_table() and self._cur_row[-1]:
                self._table_rows[-1].append(self._cur_row[-1])
                self._cur_row[-1] = []

        # ---- Tables ----
        elif tag == "table":
            if self._table_rows:
                # Flush any pending cell / row
                if self._in_table() and self._cur_cell[-1]:
                    cell = "".join(self._cur_cell[-1]).strip()
                    self._cur_row[-1].append(cell)
                if self._in_table() and self._cur_row[-1]:
                    self._table_rows[-1].append(self._cur_row[-1])

                rows = self._table_rows.pop()
                self._cur_row.pop()
                self._cur_cell.pop()

                md = _render_md_table(rows)
                if md:
                    self._out.append(f"\n\n{md}\n\n")

        # ---- Emphasis ----
        elif tag in ("b", "strong"):
            self._emit("**")
        elif tag in ("i", "em"):
            self._emit("*")

        # ---- Generic block containers ----
        elif tag in _BLOCK_OPEN_TAGS:
            self._emit("\n\n")

    def handle_data(self, data: str) -> None:
        self._emit(data)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Self-closing tags like <br /> and <hr />."""
        if self._skip:
            return
        if tag == "br":
            self._emit("\n")
        elif tag == "hr":
            self._emit("\n\n---\n\n")

    def result(self) -> str:
        text = "".join(self._out)
        text = _REF_NUMBERS.sub("", text)
        text = _TRAILING_SPACES.sub("\n", text)
        text = _BLANK_LINES.sub("\n\n", text)
        return text.strip()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def html_to_text(html: str) -> str:
    """Convert MediaWiki-rendered HTML to plain text with Markdown structure.

    - Strips HTML tags while preserving paragraph breaks, headings, and lists
    - Strips [edit] buttons, footnote reference markers [1][2][3], navboxes
    - Converts HTML tables to Markdown table format
    - Preserves bold/italic emphasis as Markdown
    """
    parser = _WikiParser()
    parser.feed(html)
    return parser.result()


def strip_html(html: str) -> str:
    """Minimal HTML stripping — remove all tags and collapse whitespace.

    Use this for short snippets (e.g. search result excerpts) where you
    only need clean text without structural formatting.
    """
    text = re.sub(r"<[^>]+>", " ", html)
    text = _REF_NUMBERS.sub("", text)
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()
