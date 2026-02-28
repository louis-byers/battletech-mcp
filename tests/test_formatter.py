"""Unit tests for sarna_mcp.utils.formatter."""

import json

from sarna_mcp.utils.formatter import (
    estimate_tokens,
    format_page_content,
    format_search_results,
    format_structured_data,
    to_json,
    to_markdown_list,
    truncate,
)

# ---------------------------------------------------------------------------
# estimate_tokens
# ---------------------------------------------------------------------------


class TestEstimateTokens:
    def test_empty_string(self):
        assert estimate_tokens("") == 0

    def test_exact_multiple_of_four(self):
        assert estimate_tokens("abcd") == 1

    def test_rounds_down(self):
        # 7 chars → 1 token (floor division)
        assert estimate_tokens("abcdefg") == 1

    def test_longer_text(self):
        assert estimate_tokens("a" * 400) == 100


# ---------------------------------------------------------------------------
# truncate
# ---------------------------------------------------------------------------


class TestTruncate:
    def test_short_text_not_truncated(self):
        text, was = truncate("hello", 100)
        assert text == "hello"
        assert was is False

    def test_exact_limit_not_truncated(self):
        text, was = truncate("hello", 5)
        assert text == "hello"
        assert was is False

    def test_over_limit_truncated(self):
        text, was = truncate("hello world", 5)
        assert text == "hello"
        assert was is True

    def test_empty_string(self):
        text, was = truncate("", 10)
        assert text == ""
        assert was is False


# ---------------------------------------------------------------------------
# format_search_results
# ---------------------------------------------------------------------------


_SAMPLE_RESULTS = [
    {
        "title": "Atlas",
        "snippet": "A 100-ton assault BattleMech.",
        "wordcount": 500,
        "pageid": 1,
    },
    {"title": "Banshee", "snippet": "", "wordcount": 0, "pageid": 2},
]


class TestFormatSearchResults:
    def test_markdown_with_query_header(self):
        output = format_search_results(
            _SAMPLE_RESULTS, "markdown", query="Atlas")
        assert '## Search results for "Atlas"' in output

    def test_markdown_numbered_items(self):
        output = format_search_results(
            _SAMPLE_RESULTS, "markdown", query="test")
        assert "**1. Atlas**" in output
        assert "**2. Banshee**" in output

    def test_markdown_snippet_included(self):
        output = format_search_results(
            _SAMPLE_RESULTS, "markdown", query="test")
        assert "A 100-ton assault BattleMech." in output

    def test_markdown_no_query_no_query_header(self):
        output = format_search_results(_SAMPLE_RESULTS, "markdown")
        assert "## Search results\n" in output
        assert "for" not in output.split("\n")[0]

    def test_json_mode_structure(self):
        output = format_search_results(_SAMPLE_RESULTS, "json", query="Atlas")
        data = json.loads(output)
        assert data["query"] == "Atlas"
        assert data["count"] == 2
        assert len(data["results"]) == 2

    def test_empty_results_markdown(self):
        output = format_search_results([], "markdown", query="xyz")
        assert "## Search results" in output

    def test_empty_results_json(self):
        output = format_search_results([], "json", query="xyz")
        data = json.loads(output)
        assert data["count"] == 0
        assert data["results"] == []


# ---------------------------------------------------------------------------
# format_page_content
# ---------------------------------------------------------------------------


class TestFormatPageContent:
    def test_markdown_title_heading(self):
        output = format_page_content("Atlas", "Body text.", [], "markdown")
        assert "# Atlas" in output

    def test_markdown_body_present(self):
        output = format_page_content("Atlas", "Body text.", [], "markdown")
        assert "Body text." in output

    def test_markdown_categories_line(self):
        output = format_page_content(
            "Atlas", "Body.", ["BattleMechs", "Assault"], "markdown"
        )
        assert "**Categories:** BattleMechs, Assault" in output

    def test_markdown_no_categories_no_line(self):
        output = format_page_content("Atlas", "Body.", [], "markdown")
        assert "**Categories:**" not in output

    def test_markdown_truncated_note_appended(self):
        output = format_page_content(
            "Atlas", "Body.", [], "markdown", truncated=True)
        assert "truncated" in output.lower()

    def test_markdown_see_also_appended(self):
        output = format_page_content(
            "Atlas", "Body.", [], "markdown", see_also=["Banshee"]
        )
        assert "See Also" in output
        assert "Banshee" in output

    def test_json_mode_structure(self):
        output = format_page_content(
            "Atlas",
            "Body.",
            ["BattleMechs"],
            "json",
            truncated=True,
            see_also=["Banshee"],
        )
        data = json.loads(output)
        assert data["title"] == "Atlas"
        assert data["content"] == "Body."
        assert data["categories"] == ["BattleMechs"]
        assert data["truncated"] is True
        assert "Banshee" in data["see_also"]

    def test_json_see_also_capped_at_eight(self):
        many = [f"Page{i}" for i in range(15)]
        output = format_page_content(
            "Atlas", "Body.", [], "json", see_also=many)
        data = json.loads(output)
        assert len(data["see_also"]) == 8


# ---------------------------------------------------------------------------
# format_structured_data
# ---------------------------------------------------------------------------


class TestFormatStructuredData:
    _DATA = {"mass": "100", "class": "Assault",
             "image": "atlas.png", "cost": ""}

    def test_markdown_title_heading(self):
        output = format_structured_data("Atlas", self._DATA, "markdown")
        assert "# Atlas" in output

    def test_markdown_field_rendered(self):
        output = format_structured_data("Atlas", self._DATA, "markdown")
        assert "**Mass:** 100" in output

    def test_skip_fields_omitted(self):
        output = format_structured_data(
            "Atlas", self._DATA, "markdown", skip_fields=frozenset({"image"})
        )
        assert "atlas.png" not in output

    def test_skip_fields_case_insensitive(self):
        output = format_structured_data(
            "Atlas", self._DATA, "markdown", skip_fields=frozenset({"IMAGE"})
        )
        assert "atlas.png" not in output

    def test_empty_value_fields_omitted(self):
        # cost is "" → should not appear
        output = format_structured_data("Atlas", self._DATA, "markdown")
        assert "**Cost:**" not in output

    def test_field_labels_applied(self):
        output = format_structured_data(
            "Atlas", {"mass": "100"}, "markdown", field_labels={"mass": "Tonnage"}
        )
        assert "**Tonnage:** 100" in output

    def test_overview_block_rendered(self):
        output = format_structured_data(
            "Atlas", {}, "markdown", overview="A fearsome BattleMech."
        )
        assert "A fearsome BattleMech." in output

    def test_overview_section_heading(self):
        output = format_structured_data(
            "Atlas", {}, "markdown", overview="Text.", overview_section="Summary"
        )
        assert "## Summary" in output

    def test_json_mode_structure(self):
        output = format_structured_data(
            "Atlas", {"mass": "100"}, "json", overview="Bio."
        )
        data = json.loads(output)
        assert data["title"] == "Atlas"
        assert data["data"]["mass"] == "100"
        assert data["overview"] == "Bio."

    def test_json_see_also_capped(self):
        many = [f"Page{i}" for i in range(15)]
        output = format_structured_data("Atlas", {}, "json", see_also=many)
        data = json.loads(output)
        assert len(data["see_also"]) == 8

    def test_json_skip_fields_applied(self):
        output = format_structured_data(
            "Atlas",
            {"image": "x.png", "mass": "100"},
            "json",
            skip_fields=frozenset({"image"}),
        )
        data = json.loads(output)
        assert "image" not in data["data"]
        assert "mass" in data["data"]


# ---------------------------------------------------------------------------
# to_json
# ---------------------------------------------------------------------------


class TestToJson:
    def test_dict_round_trips(self):
        data = {"key": "value", "num": 42}
        output = to_json(data)
        assert json.loads(output) == data

    def test_non_ascii_preserved(self):
        data = {"name": "Warhämmer"}
        output = to_json(data)
        assert "Warhämmer" in output


# ---------------------------------------------------------------------------
# to_markdown_list
# ---------------------------------------------------------------------------


class TestToMarkdownList:
    def test_with_header(self):
        output = to_markdown_list(["Atlas", "Banshee"], header="BattleMechs")
        assert "## BattleMechs" in output
        assert "- Atlas" in output
        assert "- Banshee" in output

    def test_without_header(self):
        output = to_markdown_list(["Atlas"])
        assert "##" not in output
        assert "- Atlas" in output

    def test_empty_list(self):
        output = to_markdown_list([])
        assert output == ""
