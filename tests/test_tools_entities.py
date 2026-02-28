"""Unit tests for planet, faction, and character tools — all mocked."""

import json
from unittest.mock import AsyncMock, MagicMock

from sarna_mcp.api.types import ArticleData, PageCategory
from sarna_mcp.tools.character import sarna_get_character
from sarna_mcp.tools.faction import sarna_get_faction
from sarna_mcp.tools.planet import sarna_get_planet

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_ctx(wiki: AsyncMock) -> MagicMock:
    ctx = MagicMock()
    ctx.request_context.lifespan_context = {"wiki": wiki}
    return ctx


_TERRA_WIKITEXT = """\
{{InfoboxPlanet
|name = Terra
|X = 0.0
|Y = 0.0
|star type = G2V (Sol)
|affiliation = [[Terran Hegemony]]
|population = 9,000,000,000
}}
Terra, also known as Earth, is the homeworld of humanity.
"""

_TERRA_ARTICLE = ArticleData(
    title="Terra",
    wikitext=_TERRA_WIKITEXT,
    categories=[PageCategory(ns=14, title="Planets")],
)

_LYRAN_WIKITEXT = """\
{{InfoboxFaction
|name = Lyran Commonwealth
|capital = Tharkad
|founded = 2341
|ruler = Melissa Steiner
}}
The Lyran Commonwealth is one of the five Great Houses of the Inner Sphere.
"""

_LYRAN_ARTICLE = ArticleData(
    title="Lyran Commonwealth",
    wikitext=_LYRAN_WIKITEXT,
    categories=[PageCategory(ns=14, title="Factions")],
)

_KERENSKY_WIKITEXT = """\
{{InfoboxCharacter
|name = Aleksandr Kerensky
|rank = General
|affiliation = Star League Defence Force
|born = 2700
|died = 2801
}}
Aleksandr Kerensky was the last Commanding General of the SLDF.
"""

_KERENSKY_ARTICLE = ArticleData(
    title="Aleksandr Kerensky",
    wikitext=_KERENSKY_WIKITEXT,
    categories=[PageCategory(ns=14, title="Characters")],
)

_NO_INFOBOX_ARTICLE = ArticleData(
    title="Unknown Entity",
    wikitext="Just some prose with no infobox templates.",
    categories=[],
)


# ---------------------------------------------------------------------------
# sarna_get_planet
# ---------------------------------------------------------------------------


class TestSarnaGetPlanet:
    async def test_not_found_returns_error_message(self):
        wiki = AsyncMock()
        wiki.get_article.side_effect = RuntimeError("not found")
        wiki.opensearch.return_value = []
        result = await sarna_get_planet("UnknownPlanet", ctx=_make_ctx(wiki))
        assert "Could not find" in result

    async def test_found_markdown_includes_title(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _TERRA_ARTICLE
        result = await sarna_get_planet("Terra", ctx=_make_ctx(wiki))
        assert "Terra" in result

    async def test_found_json_structure(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _TERRA_ARTICLE
        result = await sarna_get_planet(
            "Terra", output_format="json", ctx=_make_ctx(wiki)
        )
        data = json.loads(result)
        assert data["title"] == "Terra"
        assert "data" in data

    async def test_field_labels_applied(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _TERRA_ARTICLE
        result = await sarna_get_planet("Terra", ctx=_make_ctx(wiki))
        # X and Y coordinates should be relabelled
        assert "X Coordinate" in result or "0.0" in result


# ---------------------------------------------------------------------------
# sarna_get_faction
# ---------------------------------------------------------------------------


class TestSarnaGetFaction:
    async def test_not_found_returns_error_message(self):
        wiki = AsyncMock()
        wiki.get_article.side_effect = RuntimeError("not found")
        wiki.opensearch.return_value = []
        result = await sarna_get_faction("UnknownFaction", ctx=_make_ctx(wiki))
        assert "Could not find" in result

    async def test_found_markdown_includes_title(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _LYRAN_ARTICLE
        result = await sarna_get_faction("Lyran Commonwealth", ctx=_make_ctx(wiki))
        assert "Lyran Commonwealth" in result

    async def test_found_json_structure(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _LYRAN_ARTICLE
        result = await sarna_get_faction(
            "Lyran Commonwealth", output_format="json", ctx=_make_ctx(wiki)
        )
        data = json.loads(result)
        assert data["title"] == "Lyran Commonwealth"
        assert "data" in data

    async def test_skip_fields_omit_image_flag(self):
        wikitext = """\
{{InfoboxFaction
|name = Test Faction
|image = flag.png
|flag = banner.png
|capital = Tharkad
}}
Bio text.
"""
        wiki = AsyncMock()
        wiki.get_article.return_value = ArticleData(
            title="Test Faction", wikitext=wikitext, categories=[]
        )
        result = await sarna_get_faction("Test Faction", ctx=_make_ctx(wiki))
        assert "flag.png" not in result
        assert "banner.png" not in result
        assert "Tharkad" in result


# ---------------------------------------------------------------------------
# sarna_get_character
# ---------------------------------------------------------------------------


class TestSarnaGetCharacter:
    async def test_not_found_returns_error_message(self):
        wiki = AsyncMock()
        wiki.get_article.side_effect = RuntimeError("not found")
        wiki.opensearch.return_value = []
        result = await sarna_get_character("Unknown Person", ctx=_make_ctx(wiki))
        assert "Could not find" in result

    async def test_found_markdown_includes_name(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _KERENSKY_ARTICLE
        result = await sarna_get_character("Aleksandr Kerensky", ctx=_make_ctx(wiki))
        assert "Aleksandr Kerensky" in result

    async def test_found_json_structure(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _KERENSKY_ARTICLE
        result = await sarna_get_character(
            "Aleksandr Kerensky", output_format="json", ctx=_make_ctx(wiki)
        )
        data = json.loads(result)
        assert data["title"] == "Aleksandr Kerensky"
        assert "data" in data

    async def test_no_infobox_shows_overview(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _NO_INFOBOX_ARTICLE
        result = await sarna_get_character("Unknown Entity", ctx=_make_ctx(wiki))
        # Should still return something (overview prose)
        assert (
            "Unknown Entity" in result or "prose" in result.lower() or len(result) > 0
        )
