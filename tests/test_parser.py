"""Unit tests for sarna_mcp.utils.parser."""


from sarna_mcp.utils.parser import (
    _clean_infobox_value,
    extract_infobox,
    extract_intro,
    extract_plain_text,
    extract_section_headings,
    extract_sections,
    extract_see_also,
    wikitext_to_plain,
)

# ---------------------------------------------------------------------------
# _clean_infobox_value
# ---------------------------------------------------------------------------


class TestCleanInfoboxValue:
    def test_strips_ref_open_close(self):
        raw = "Some text<ref>citation</ref> here"
        assert _clean_infobox_value(raw) == "Some text here"

    def test_strips_ref_named(self):
        raw = 'Value<ref name="foo">citation</ref>'
        assert _clean_infobox_value(raw) == "Value"

    def test_strips_ref_self_closing(self):
        raw = 'Value<ref name="foo" />'
        assert _clean_infobox_value(raw) == "Value"

    def test_strips_ref_multiline(self):
        raw = "Before<ref>\nlong\ncitation\n</ref>After"
        result = _clean_infobox_value(raw)
        assert "ref" not in result.lower()
        assert "Before" in result
        assert "After" in result

    def test_strips_wikilinks(self):
        raw = "[[Hesperus II]]"
        assert _clean_infobox_value(raw) == "Hesperus II"

    def test_strips_wikilinks_with_display_text(self):
        raw = "[[Hesperus II|Hesperus]]"
        assert _clean_infobox_value(raw) == "Hesperus"

    def test_strips_html_tags(self):
        raw = "text <br/> more"
        result = _clean_infobox_value(raw)
        assert "<" not in result
        assert "text" in result
        assert "more" in result

    def test_plain_text_unchanged(self):
        raw = "100"
        assert _clean_infobox_value(raw) == "100"

    def test_preserves_separator(self):
        """The ---- manufacturer separator must survive."""
        raw = "Defiance Industries----Various"
        result = _clean_infobox_value(raw)
        assert "----" in result

    def test_preserves_newlines_in_armament(self):
        """Bullet-list armament lines should survive as newline-separated text."""
        raw = "* 1x AC/20\n* 1x LRM-20"
        result = _clean_infobox_value(raw)
        assert "AC/20" in result
        assert "LRM-20" in result


# ---------------------------------------------------------------------------
# extract_infobox
# ---------------------------------------------------------------------------

ATLAS_WIKITEXT = """\
{{InfoBoxBattleMech
|name = Atlas
|mass = 100
|class = Assault
|Tech Base = Inner Sphere
|manufacturer = Defiance Industries<ref>TRO p.1</ref>----Various
|production year = 2755
|BV (2.0) = 1,897
}}
The Atlas is a BattleMech.
"""

NAVBOX_FIRST_WIKITEXT = """\
{{NavboxBattleMech|group=Assault}}
{{InfoBoxBattleMech
|name = Atlas
|mass = 100
}}
"""

NO_INFOBOX_WIKITEXT = """\
{{NavboxBattleMech|group=Assault}}
Just a nav template, no infobox.
"""


class TestExtractInfobox:
    def test_auto_detect_finds_infobox(self):
        result = extract_infobox(ATLAS_WIKITEXT)
        assert result["mass"] == "100"
        assert result["class"] == "Assault"

    def test_auto_detect_skips_non_infobox_templates(self):
        result = extract_infobox(NAVBOX_FIRST_WIKITEXT)
        assert result.get("name") == "Atlas"

    def test_exact_name_match(self):
        result = extract_infobox(ATLAS_WIKITEXT, "InfoBoxBattleMech")
        assert result["mass"] == "100"

    def test_exact_name_case_insensitive(self):
        result = extract_infobox(ATLAS_WIKITEXT, "infoboxbattlemech")
        assert result["mass"] == "100"

    def test_wrong_name_returns_empty(self):
        result = extract_infobox(ATLAS_WIKITEXT, "InfoBoxPlanet")
        assert result == {}

    def test_no_templates_returns_empty(self):
        result = extract_infobox("No templates here.")
        assert result == {}

    def test_no_infobox_template_returns_empty(self):
        result = extract_infobox(NO_INFOBOX_WIKITEXT)
        assert result == {}

    def test_ref_tags_stripped_from_values(self):
        result = extract_infobox(ATLAS_WIKITEXT)
        assert "ref" not in result["manufacturer"].lower()

    def test_separator_preserved_in_manufacturer(self):
        result = extract_infobox(ATLAS_WIKITEXT)
        assert "----" in result["manufacturer"]

    def test_tech_base_field(self):
        result = extract_infobox(ATLAS_WIKITEXT)
        assert result["Tech Base"] == "Inner Sphere"

    def test_production_year(self):
        result = extract_infobox(ATLAS_WIKITEXT)
        assert result["production year"] == "2755"


# ---------------------------------------------------------------------------
# extract_sections
# ---------------------------------------------------------------------------

SECTIONED_WIKITEXT = """\
{{InfoBoxBattleMech|name=Atlas}}
The Atlas is a 100-ton assault BattleMech.

== Description ==
The Atlas is fearsome.

=== Variants ===
Several variants exist.

== History ==
First produced in 2755.
"""

HEADINGLESS_WIKITEXT = "Just plain text, no headings at all."


class TestExtractSections:
    def test_intro_section_level_zero(self):
        sections = extract_sections(SECTIONED_WIKITEXT)
        intro = next(
            (s for s in sections if s["title"] == "Introduction"), None)
        assert intro is not None
        assert intro["level"] == 0

    def test_intro_excludes_infobox_content(self):
        sections = extract_sections(SECTIONED_WIKITEXT)
        intro = next(s for s in sections if s["title"] == "Introduction")
        # The infobox template itself should be stripped; prose should remain
        assert "Atlas" in intro["content"]

    def test_level_two_section(self):
        sections = extract_sections(SECTIONED_WIKITEXT)
        desc = next((s for s in sections if s["title"] == "Description"), None)
        assert desc is not None
        assert desc["level"] == 2
        assert "fearsome" in desc["content"]

    def test_level_three_subsection(self):
        sections = extract_sections(SECTIONED_WIKITEXT)
        variants = next(
            (s for s in sections if s["title"] == "Variants"), None)
        assert variants is not None
        assert variants["level"] == 3

    def test_all_sections_present(self):
        sections = extract_sections(SECTIONED_WIKITEXT)
        titles = [s["title"] for s in sections]
        assert "Description" in titles
        assert "Variants" in titles
        assert "History" in titles

    def test_no_headings_returns_intro_only(self):
        sections = extract_sections(HEADINGLESS_WIKITEXT)
        assert len(sections) == 1
        assert sections[0]["title"] == "Introduction"

    def test_empty_sections_omitted(self):
        wikitext = "Intro.\n== Empty ==\n== Content ==\nSome text."
        sections = extract_sections(wikitext)
        titles = [s["title"] for s in sections]
        assert "Empty" not in titles
        assert "Content" in titles


# ---------------------------------------------------------------------------
# extract_intro
# ---------------------------------------------------------------------------


class TestExtractIntro:
    def test_returns_text_before_first_heading(self):
        wikitext = "Intro paragraph.\n== Section ==\nSection text."
        intro = extract_intro(wikitext)
        assert "Intro paragraph" in intro
        assert "Section text" not in intro

    def test_strips_infobox_template(self):
        wikitext = "{{InfoBox|x=1}}\nThe Atlas is a mech."
        intro = extract_intro(wikitext)
        assert "InfoBox" not in intro
        assert "Atlas" in intro

    def test_no_headings_returns_full_text(self):
        wikitext = "All text, no headings."
        assert "All text" in extract_intro(wikitext)

    def test_empty_article_returns_empty(self):
        assert extract_intro("") == ""


# ---------------------------------------------------------------------------
# extract_section_headings
# ---------------------------------------------------------------------------


class TestExtractSectionHeadings:
    def test_returns_level_and_title(self):
        wikitext = "== Foo ==\n=== Bar ===\n== Baz =="
        headings = extract_section_headings(wikitext)
        assert headings == [(2, "Foo"), (3, "Bar"), (2, "Baz")]

    def test_no_headings_returns_empty(self):
        assert extract_section_headings("No headings.") == []


# ---------------------------------------------------------------------------
# wikitext_to_plain
# ---------------------------------------------------------------------------


class TestWikitextToPlain:
    def test_renders_headings_as_markdown(self):
        wikitext = "== Section ==\nText."
        plain = wikitext_to_plain(wikitext)
        assert "## Section" in plain

    def test_strips_wikilinks(self):
        wikitext = "See [[Atlas]] for details."
        plain = wikitext_to_plain(wikitext)
        assert "[[" not in plain
        assert "Atlas" in plain


# ---------------------------------------------------------------------------
# extract_see_also
# ---------------------------------------------------------------------------

SEE_ALSO_WIKITEXT = """\
== Description ==
The Atlas is a BattleMech.

== See also ==
* [[Banshee]]
* [[King Crab]]

== References ==
Some refs.
"""

SEE_ALSO_PIPE_WIKITEXT = """\
== See also ==
* [[Timber Wolf|Mad Cat]]
* [[Atlas]]
"""

SEE_ALSO_CASE_WIKITEXT = """\
== See Also ==
* [[Hunchback]]
"""

SEE_ALSO_LOWER_WIKITEXT = """\
== see also ==
* [[Stalker]]
"""


class TestExtractSeeAlso:
    def test_no_see_also_section_returns_empty(self):
        wikitext = "== Description ==\nThe Atlas.\n== History ==\nOld."
        assert extract_see_also(wikitext) == []

    def test_extracts_simple_links(self):
        result = extract_see_also(SEE_ALSO_WIKITEXT)
        assert "Banshee" in result
        assert "King Crab" in result

    def test_extracts_target_not_display_text(self):
        """[[Timber Wolf|Mad Cat]] should yield 'Timber Wolf', not 'Mad Cat'."""
        result = extract_see_also(SEE_ALSO_PIPE_WIKITEXT)
        assert "Timber Wolf" in result
        assert "Mad Cat" not in result

    def test_links_after_next_heading_excluded(self):
        """Links under == References == must not bleed into results."""
        result = extract_see_also(SEE_ALSO_WIKITEXT)
        # 'References' section text should not appear as a link
        assert "References" not in result

    def test_case_insensitive_see_also_heading(self):
        assert extract_see_also(SEE_ALSO_CASE_WIKITEXT) == ["Hunchback"]

    def test_lowercase_see_also_heading(self):
        assert extract_see_also(SEE_ALSO_LOWER_WIKITEXT) == ["Stalker"]

    def test_empty_wikitext_returns_empty(self):
        assert extract_see_also("") == []


# ---------------------------------------------------------------------------
# extract_plain_text
# ---------------------------------------------------------------------------


class TestExtractPlainText:
    def test_strips_templates(self):
        wikitext = "{{InfoBoxBattleMech|name=Atlas}}\nThe Atlas is a BattleMech."
        result = extract_plain_text(wikitext)
        assert "InfoBoxBattleMech" not in result
        assert "Atlas" in result

    def test_strips_wikilinks_keeps_display_text(self):
        wikitext = "See [[Atlas]] and [[Timber Wolf|Mad Cat]]."
        result = extract_plain_text(wikitext)
        assert "[[" not in result
        assert "Atlas" in result
        assert "Mad Cat" in result

    def test_empty_string_returns_empty(self):
        assert extract_plain_text("") == ""
