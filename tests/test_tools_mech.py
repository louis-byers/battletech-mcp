"""Unit tests for sarna_mcp.tools.mech — wiki client and Context are mocked."""

import json
from unittest.mock import AsyncMock, MagicMock

from sarna_mcp.api.types import ArticleData, PageCategory
from sarna_mcp.tools.mech import _build_mech_markdown, _resolve_article, sarna_get_mech

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_ctx(wiki: AsyncMock) -> MagicMock:
    ctx = MagicMock()
    ctx.request_context.lifespan_context = {"wiki": wiki}
    return ctx


_ATLAS_WIKITEXT = """\
{{InfoBoxBattleMech
|name = Atlas
|mass = 100
|class = Assault
|Tech Base = Inner Sphere
|manufacturer = Defiance Industries----Various
|production year = 2755
|engine = 300 Vlar
|speed = 54 km/h
|armor = Standard
|heat sinks = 20
|BV (2.0) = 1,897
|armament = * 1x AC/20
* 1x LRM-20
}}
The Atlas is a fearsome BattleMech.

== Variants ==
Several variants exist.

== See also ==
* [[Banshee]]
"""

_ATLAS_ARTICLE = ArticleData(
    title="Atlas",
    wikitext=_ATLAS_WIKITEXT,
    categories=[PageCategory(ns=14, title="BattleMechs")],
)

_NO_INFOBOX_WIKITEXT = """\
The Foobar is an obscure unit with no infobox.
"""

_NO_INFOBOX_ARTICLE = ArticleData(
    title="Foobar",
    wikitext=_NO_INFOBOX_WIKITEXT,
    categories=[],
)


# ---------------------------------------------------------------------------
# _build_mech_markdown
# ---------------------------------------------------------------------------


class TestBuildMechMarkdown:
    _FULL_INFOBOX = {
        "mass": "100",
        "class": "Assault",
        "Tech Base": "Inner Sphere",
        "manufacturer": "Defiance Industries----Various",
        "production year": "2755",
        "engine": "300 Vlar",
        "speed": "54 km/h",
        "armor": "Standard",
        "heat sinks": "20",
        "BV (2.0)": "1,897",
        "armament": "* 1x AC/20\n* 1x LRM-20",
    }

    def test_includes_title_heading(self):
        result = _build_mech_markdown(
            "Atlas", self._FULL_INFOBOX, "", [], False)
        assert "# Atlas" in result

    def test_includes_tonnage_and_class(self):
        result = _build_mech_markdown(
            "Atlas", self._FULL_INFOBOX, "", [], False)
        assert "100 tons" in result
        assert "Assault" in result

    def test_single_manufacturer(self):
        infobox = {"manufacturer": "Defiance Industries"}
        result = _build_mech_markdown("Atlas", infobox, "", [], False)
        assert "**Manufacturer:** Defiance Industries" in result

    def test_multiple_manufacturers_as_list(self):
        result = _build_mech_markdown(
            "Atlas", self._FULL_INFOBOX, "", [], False)
        assert "**Manufacturers:**" in result
        assert "- Defiance Industries" in result
        assert "- Various" in result

    def test_armament_listed(self):
        result = _build_mech_markdown(
            "Atlas", self._FULL_INFOBOX, "", [], False)
        assert "## Armament" in result
        assert "1x AC/20" in result
        assert "1x LRM-20" in result

    def test_has_variants_note(self):
        result = _build_mech_markdown("Atlas", {}, "", [], True)
        assert "Variants" in result

    def test_empty_infobox_only_title(self):
        result = _build_mech_markdown("Atlas", {}, "", [], False)
        assert "# Atlas" in result
        # No combat profile section when infobox is empty
        assert "## Combat Profile" not in result

    def test_intro_in_overview(self):
        result = _build_mech_markdown("Atlas", {}, "Fearsome mech.", [], False)
        assert "Fearsome mech." in result

    def test_see_also_footer(self):
        result = _build_mech_markdown(
            "Atlas", {}, "", ["Banshee", "King Crab"], False)
        assert "Banshee" in result
        assert "King Crab" in result


# ---------------------------------------------------------------------------
# _resolve_article
# ---------------------------------------------------------------------------


class TestResolveArticle:
    async def test_direct_lookup_success(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _ATLAS_ARTICLE
        result = await _resolve_article(wiki, "Atlas")
        assert result is not None
        assert result.title == "Atlas"
        wiki.opensearch.assert_not_called()

    async def test_falls_back_to_opensearch(self):
        wiki = AsyncMock()
        wiki.get_article.side_effect = [
            RuntimeError("not found"), _ATLAS_ARTICLE]
        wiki.opensearch.return_value = ["Atlas"]
        result = await _resolve_article(wiki, "atlas")
        assert result is not None
        assert result.title == "Atlas"

    async def test_all_opensearch_titles_fail_returns_none(self):
        wiki = AsyncMock()
        wiki.get_article.side_effect = RuntimeError("not found")
        wiki.opensearch.return_value = ["Atlas", "Atlas II"]
        result = await _resolve_article(wiki, "atlas")
        assert result is None

    async def test_opensearch_error_returns_none(self):
        wiki = AsyncMock()
        wiki.get_article.side_effect = RuntimeError("not found")
        wiki.opensearch.side_effect = RuntimeError("search failed")
        result = await _resolve_article(wiki, "atlas")
        assert result is None


# ---------------------------------------------------------------------------
# sarna_get_mech
# ---------------------------------------------------------------------------


class TestSarnaGetMech:
    async def test_not_found_returns_error_message(self):
        wiki = AsyncMock()
        wiki.get_article.side_effect = RuntimeError("not found")
        wiki.opensearch.return_value = []
        result = await sarna_get_mech("UnknownMech", ctx=_make_ctx(wiki))
        assert "Could not find" in result

    async def test_found_with_infobox_markdown(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _ATLAS_ARTICLE
        result = await sarna_get_mech("Atlas", ctx=_make_ctx(wiki))
        assert "# Atlas" in result
        assert "100 tons" in result
        assert "Assault" in result

    async def test_found_with_infobox_json(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _ATLAS_ARTICLE
        result = await sarna_get_mech(
            "Atlas", output_format="json", ctx=_make_ctx(wiki)
        )
        data = json.loads(result)
        assert data["title"] == "Atlas"
        assert "mass" in data["data"]
        assert data["data"]["mass"] == "100"

    async def test_found_without_infobox_markdown_fallback(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _NO_INFOBOX_ARTICLE
        result = await sarna_get_mech("Foobar", ctx=_make_ctx(wiki))
        assert "No BattleMech infobox" in result or "Foobar" in result

    async def test_found_without_infobox_json_fallback(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _NO_INFOBOX_ARTICLE
        result = await sarna_get_mech(
            "Foobar", output_format="json", ctx=_make_ctx(wiki)
        )
        data = json.loads(result)
        assert data["title"] == "Foobar"
        assert data["data"] == {}
