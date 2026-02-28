"""Unit tests for sarna_mcp.utils.html_to_text."""

import pytest

from sarna_mcp.utils.html_to_text import _render_md_table, html_to_text, strip_html


# ---------------------------------------------------------------------------
# strip_html
# ---------------------------------------------------------------------------


class TestStripHtml:
    def test_strips_tags(self):
        assert strip_html("<b>hello</b>") == "hello"

    def test_collapses_whitespace(self):
        result = strip_html("<p>foo  </p>   <p>bar</p>")
        assert "  " not in result
        assert "foo" in result
        assert "bar" in result

    def test_removes_ref_numbers(self):
        assert "[1]" not in strip_html("text[1] more[23]")

    def test_empty_string(self):
        assert strip_html("") == ""

    def test_plain_text_unchanged(self):
        assert strip_html("hello world") == "hello world"

    def test_mixed_tags_and_text(self):
        result = strip_html("<i>italic</i> and <b>bold</b>")
        assert "italic" in result
        assert "bold" in result
        assert "<" not in result


# ---------------------------------------------------------------------------
# html_to_text
# ---------------------------------------------------------------------------


class TestHtmlToText:
    def test_paragraph_produces_text(self):
        result = html_to_text("<p>Hello world.</p>")
        assert "Hello world." in result

    def test_h2_becomes_markdown_heading(self):
        result = html_to_text("<h2>Section</h2>")
        assert "## Section" in result

    def test_h3_becomes_markdown_heading(self):
        result = html_to_text("<h3>Sub</h3>")
        assert "### Sub" in result

    def test_bold_becomes_markdown_bold(self):
        result = html_to_text("<b>strong</b>")
        assert "**strong**" in result

    def test_strong_becomes_markdown_bold(self):
        result = html_to_text("<strong>strong</strong>")
        assert "**strong**" in result

    def test_italic_becomes_markdown_italic(self):
        result = html_to_text("<i>em</i>")
        assert "*em*" in result

    def test_em_becomes_markdown_italic(self):
        result = html_to_text("<em>em</em>")
        assert "*em*" in result

    def test_list_item_becomes_markdown_bullet(self):
        result = html_to_text("<ul><li>Item</li></ul>")
        assert "- Item" in result

    def test_br_becomes_newline(self):
        result = html_to_text("before<br>after")
        assert "before" in result
        assert "after" in result
        # There should be a newline between them in the raw output
        assert "\n" in result

    def test_mw_editsection_class_skipped(self):
        html = '<p>Text</p><span class="mw-editsection">[edit]</span>'
        result = html_to_text(html)
        assert "[edit]" not in result
        assert "Text" in result

    def test_navbox_class_skipped(self):
        html = '<p>Text</p><div class="navbox">NavContent</div>'
        result = html_to_text(html)
        assert "NavContent" not in result
        assert "Text" in result

    def test_reference_class_skipped(self):
        html = '<p>Text</p><sup class="reference">[1]</sup>'
        result = html_to_text(html)
        assert "Text" in result
        # The reference marker itself is skipped via CSS class
        # (the [1] ref number cleanup also strips stray ones)

    def test_stray_ref_numbers_stripped(self):
        result = html_to_text("<p>Text[1][23] here.</p>")
        assert "[1]" not in result
        assert "[23]" not in result

    def test_script_content_stripped(self):
        result = html_to_text("<p>Visible</p><script>secret()</script>")
        assert "secret" not in result
        assert "Visible" in result

    def test_multiple_blank_lines_collapsed(self):
        html = "<p>A</p><p>B</p><p>C</p>"
        result = html_to_text(html)
        # No run of 3+ consecutive newlines
        assert "\n\n\n" not in result

    def test_empty_string_returns_empty(self):
        assert html_to_text("") == ""


# ---------------------------------------------------------------------------
# _render_md_table
# ---------------------------------------------------------------------------


class TestRenderMdTable:
    def test_empty_rows_returns_empty_string(self):
        assert _render_md_table([]) == ""

    def test_whitespace_only_rows_filtered(self):
        rows = [["Header"], ["   "], ["Data"]]
        result = _render_md_table(rows)
        # Should have header + sep + data but not the whitespace-only row
        assert result != ""
        lines = result.splitlines()
        # First line is header, second is separator, rest are data
        assert "Header" in lines[0]

    def test_two_column_table_structure(self):
        rows = [["Name", "Tonnage"], ["Atlas", "100"], ["Locust", "20"]]
        result = _render_md_table(rows)
        assert "| Name | Tonnage |" in result
        assert "| --- | --- |" in result
        assert "| Atlas | 100 |" in result
        assert "| Locust | 20 |" in result

    def test_uneven_rows_padded(self):
        rows = [["A", "B", "C"], ["X"]]  # second row has only 1 cell
        result = _render_md_table(rows)
        # Should not raise; data row padded with empty cells
        assert "| X |" in result

    def test_single_row_header_only(self):
        rows = [["Header1", "Header2"]]
        result = _render_md_table(rows)
        assert "| Header1 | Header2 |" in result
        assert "| --- | --- |" in result
        # No data rows below the separator
        lines = [l for l in result.splitlines() if l.strip()]
        assert len(lines) == 2  # header + separator only
