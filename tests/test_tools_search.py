"""Unit tests for sarna_mcp.tools.search — wiki client and Context are mocked."""

import json
from unittest.mock import AsyncMock, MagicMock

from sarna_mcp.api.types import ArticleData, PageCategory, SearchResult
from sarna_mcp.tools.search import sarna_get_page, sarna_opensearch, sarna_search

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_ctx(wiki: AsyncMock) -> MagicMock:
    ctx = MagicMock()
    ctx.request_context.lifespan_context = {"wiki": wiki}
    return ctx


def _search_result(title: str, snippet: str = "", wordcount: int = 0) -> SearchResult:
    return SearchResult(title=title, pageid=1, snippet=snippet, wordcount=wordcount)


_ATLAS_WIKITEXT = """\
{{InfoBoxBattleMech
|name = Atlas
|mass = 100
|class = Assault
}}
The Atlas is a fearsome 100-ton assault BattleMech.

== Description ==
It is large.

== See also ==
* [[Banshee]]
"""

_ATLAS_CATEGORIES = [PageCategory(ns=14, title="BattleMechs")]

_ATLAS_ARTICLE = ArticleData(
    title="Atlas",
    wikitext=_ATLAS_WIKITEXT,
    categories=_ATLAS_CATEGORIES,
)


# ---------------------------------------------------------------------------
# sarna_search
# ---------------------------------------------------------------------------


class TestSarnaSearch:
    async def test_success_markdown(self):
        wiki = AsyncMock()
        wiki.search.return_value = [
            _search_result("Atlas", snippet="A 100-ton mech.", wordcount=500)
        ]
        result = await sarna_search("Atlas", ctx=_make_ctx(wiki))
        assert "Atlas" in result
        assert "A 100-ton mech." in result

    async def test_success_json(self):
        wiki = AsyncMock()
        wiki.search.return_value = [_search_result("Atlas", snippet="Mech.")]
        result = await sarna_search("Atlas", output_format="json", ctx=_make_ctx(wiki))
        data = json.loads(result)
        assert data["count"] == 1
        assert data["results"][0]["title"] == "Atlas"

    async def test_no_results_markdown(self):
        wiki = AsyncMock()
        wiki.search.return_value = []
        result = await sarna_search("xyz", ctx=_make_ctx(wiki))
        assert "No results" in result

    async def test_no_results_json(self):
        wiki = AsyncMock()
        wiki.search.return_value = []
        result = await sarna_search("xyz", output_format="json", ctx=_make_ctx(wiki))
        data = json.loads(result)
        assert data["count"] == 0
        assert data["results"] == []

    async def test_wiki_error_returns_error_string(self):
        wiki = AsyncMock()
        wiki.search.side_effect = RuntimeError("network failure")
        result = await sarna_search("Atlas", ctx=_make_ctx(wiki))
        assert "failed" in result.lower() or "error" in result.lower()


# ---------------------------------------------------------------------------
# sarna_opensearch
# ---------------------------------------------------------------------------


class TestSarnaOpensearch:
    async def test_success_markdown(self):
        wiki = AsyncMock()
        wiki.opensearch.return_value = ["Atlas", "Atlas II"]
        result = await sarna_opensearch("Atlas", ctx=_make_ctx(wiki))
        assert "Atlas" in result
        assert "Atlas II" in result

    async def test_success_json(self):
        wiki = AsyncMock()
        wiki.opensearch.return_value = ["Atlas", "Atlas II"]
        result = await sarna_opensearch(
            "Atlas", output_format="json", ctx=_make_ctx(wiki)
        )
        data = json.loads(result)
        assert data["count"] == 2
        assert "Atlas" in data["titles"]

    async def test_no_results_markdown(self):
        wiki = AsyncMock()
        wiki.opensearch.return_value = []
        result = await sarna_opensearch("xyz", ctx=_make_ctx(wiki))
        assert "No pages" in result

    async def test_error_returns_error_string(self):
        wiki = AsyncMock()
        wiki.opensearch.side_effect = RuntimeError("timeout")
        result = await sarna_opensearch("Atlas", ctx=_make_ctx(wiki))
        assert "failed" in result.lower() or "error" in result.lower()


# ---------------------------------------------------------------------------
# sarna_get_page
# ---------------------------------------------------------------------------


class TestSarnaGetPage:
    async def test_summary_markdown_includes_intro(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _ATLAS_ARTICLE
        result = await sarna_get_page("Atlas", format="summary", ctx=_make_ctx(wiki))
        assert "Atlas" in result
        assert "fearsome" in result

    async def test_summary_json_structure(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _ATLAS_ARTICLE
        result = await sarna_get_page(
            "Atlas", format="summary", output_format="json", ctx=_make_ctx(wiki)
        )
        data = json.loads(result)
        assert data["title"] == "Atlas"
        assert "content" in data
        assert "categories" in data

    async def test_sections_markdown_lists_headings(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _ATLAS_ARTICLE
        result = await sarna_get_page("Atlas", format="sections", ctx=_make_ctx(wiki))
        assert "Description" in result

    async def test_sections_json_structure(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _ATLAS_ARTICLE
        result = await sarna_get_page(
            "Atlas", format="sections", output_format="json", ctx=_make_ctx(wiki)
        )
        data = json.loads(result)
        assert "sections" in data
        assert any(s["title"] == "Description" for s in data["sections"])

    async def test_full_markdown_includes_section_content(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _ATLAS_ARTICLE
        result = await sarna_get_page("Atlas", format="full", ctx=_make_ctx(wiki))
        assert "Description" in result or "It is large" in result

    async def test_full_truncated_content(self):
        wiki = AsyncMock()
        # Create article with a very large wikitext body
        big_wikitext = "A" * 20_000
        wiki.get_article.return_value = ArticleData(
            title="BigPage", wikitext=big_wikitext, categories=[]
        )
        result = await sarna_get_page("BigPage", format="full", ctx=_make_ctx(wiki))
        assert "truncated" in result.lower()

    async def test_page_not_found_returns_error(self):
        wiki = AsyncMock()
        wiki.get_article.side_effect = RuntimeError(
            "Page not found: 'NonExistent'")
        result = await sarna_get_page("NonExistent", ctx=_make_ctx(wiki))
        assert "Could not retrieve" in result or "not found" in result.lower()

    async def test_see_also_in_summary(self):
        wiki = AsyncMock()
        wiki.get_article.return_value = _ATLAS_ARTICLE
        result = await sarna_get_page("Atlas", format="summary", ctx=_make_ctx(wiki))
        assert "Banshee" in result
