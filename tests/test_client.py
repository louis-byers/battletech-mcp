"""Unit tests for sarna_mcp.api.client — all HTTP calls are mocked."""

from unittest.mock import AsyncMock

import pytest

from sarna_mcp.api.client import MediaWikiClient
from sarna_mcp.api.types import (
    ArticleData,
    CategoryMember,
    CategoryResult,
    PageContent,
    SearchResult,
)

# ---------------------------------------------------------------------------
# Fixture: client with mocked _get
# ---------------------------------------------------------------------------


def _make_client() -> tuple[MediaWikiClient, AsyncMock]:
    """Return a (MediaWikiClient, AsyncMock) pair where _get is replaced."""
    client = MediaWikiClient.__new__(MediaWikiClient)
    mock = AsyncMock()
    client._get = mock  # type: ignore[method-assign]
    client._last_request_at = 0.0
    return client, mock


# ---------------------------------------------------------------------------
# search
# ---------------------------------------------------------------------------


class TestSearch:
    async def test_success_returns_search_results(self):
        client, mock_get = _make_client()
        mock_get.return_value = {
            "query": {
                "search": [
                    {
                        "title": "Atlas",
                        "pageid": 1,
                        "snippet": "A mech.",
                        "size": 100,
                        "wordcount": 50,
                    },
                    {
                        "title": "Atlas II",
                        "pageid": 2,
                        "snippet": "",
                        "size": 50,
                        "wordcount": 20,
                    },
                ]
            }
        }
        results = await client.search("Atlas", limit=5)
        assert len(results) == 2
        assert isinstance(results[0], SearchResult)
        assert results[0].title == "Atlas"
        assert results[0].pageid == 1

    async def test_empty_results(self):
        client, mock_get = _make_client()
        mock_get.return_value = {"query": {"search": []}}
        results = await client.search("xyz")
        assert results == []

    async def test_api_error_raises_runtime_error(self):
        client, mock_get = _make_client()
        mock_get.side_effect = RuntimeError(
            "MediaWiki API error [invalid]: bad request"
        )
        with pytest.raises(RuntimeError, match="MediaWiki API error"):
            await client.search("Atlas")

    async def test_passes_limit_to_api(self):
        client, mock_get = _make_client()
        mock_get.return_value = {"query": {"search": []}}
        await client.search("Atlas", limit=7)
        call_kwargs = mock_get.call_args.kwargs
        assert call_kwargs["srlimit"] == 7


# ---------------------------------------------------------------------------
# opensearch
# ---------------------------------------------------------------------------


class TestOpensearch:
    async def test_success_returns_title_list(self):
        client, mock_get = _make_client()
        mock_get.return_value = [
            "Atlas",
            ["Atlas", "Atlas II", "Atlas (system)"],
            [],
            [],
        ]
        results = await client.opensearch("Atlas")
        assert results == ["Atlas", "Atlas II", "Atlas (system)"]

    async def test_malformed_response_returns_empty(self):
        client, mock_get = _make_client()
        mock_get.return_value = {"unexpected": "dict"}
        results = await client.opensearch("Atlas")
        assert results == []

    async def test_empty_titles_returns_empty(self):
        client, mock_get = _make_client()
        mock_get.return_value = ["Atlas", [], [], []]
        results = await client.opensearch("Atlas")
        assert results == []


# ---------------------------------------------------------------------------
# get_page
# ---------------------------------------------------------------------------


class TestGetPage:
    async def test_success_returns_page_content(self):
        client, mock_get = _make_client()
        mock_get.return_value = {
            "parse": {
                "title": "Atlas",
                "pageid": 1,
                "text": "<p>The Atlas is a mech.</p>",
                "categories": [
                    {"category": "BattleMechs"},
                    {"category": "Assault_BattleMechs"},
                ],
            }
        }
        page = await client.get_page("Atlas")
        assert isinstance(page, PageContent)
        assert page.title == "Atlas"
        assert "Atlas" in page.html
        assert len(page.categories) == 2

    async def test_missing_parse_key_raises(self):
        client, mock_get = _make_client()
        mock_get.return_value = {}
        with pytest.raises(RuntimeError, match="Page not found"):
            await client.get_page("NonExistent")

    async def test_none_parse_raises(self):
        client, mock_get = _make_client()
        mock_get.return_value = {"parse": None}
        with pytest.raises(RuntimeError, match="Page not found"):
            await client.get_page("NonExistent")


# ---------------------------------------------------------------------------
# get_page_wikitext
# ---------------------------------------------------------------------------


class TestGetPageWikitext:
    async def test_success_returns_string(self):
        client, mock_get = _make_client()
        mock_get.return_value = {
            "parse": {"wikitext": "{{InfoBoxBattleMech|name=Atlas}}"}
        }
        wikitext = await client.get_page_wikitext("Atlas")
        assert wikitext == "{{InfoBoxBattleMech|name=Atlas}}"

    async def test_missing_parse_raises(self):
        client, mock_get = _make_client()
        mock_get.return_value = {}
        with pytest.raises(RuntimeError, match="Page not found"):
            await client.get_page_wikitext("NonExistent")


# ---------------------------------------------------------------------------
# get_category_members
# ---------------------------------------------------------------------------


class TestGetCategoryMembers:
    async def test_success_returns_category_result(self):
        client, mock_get = _make_client()
        mock_get.return_value = {
            "query": {
                "categorymembers": [
                    {"title": "Atlas", "ns": 0, "pageid": 1},
                    {"title": "Banshee", "ns": 0, "pageid": 2},
                ]
            }
        }
        result = await client.get_category_members("Assault BattleMechs")
        assert isinstance(result, CategoryResult)
        assert len(result.members) == 2
        assert isinstance(result.members[0], CategoryMember)
        assert result.members[0].title == "Atlas"

    async def test_continue_token_set(self):
        client, mock_get = _make_client()
        mock_get.return_value = {
            "query": {"categorymembers": [{"title": "Atlas", "ns": 0, "pageid": 1}]},
            "continue": {"cmcontinue": "abc123"},
        }
        result = await client.get_category_members("BattleMechs")
        assert result.continue_from == "abc123"

    async def test_no_continue_token_is_none(self):
        client, mock_get = _make_client()
        mock_get.return_value = {"query": {"categorymembers": []}}
        result = await client.get_category_members("BattleMechs")
        assert result.continue_from is None

    async def test_auto_adds_category_prefix(self):
        client, mock_get = _make_client()
        mock_get.return_value = {"query": {"categorymembers": []}}
        await client.get_category_members("Assault BattleMechs")
        call_kwargs = mock_get.call_args.kwargs
        assert call_kwargs["cmtitle"] == "Category:Assault BattleMechs"

    async def test_does_not_double_prefix(self):
        client, mock_get = _make_client()
        mock_get.return_value = {"query": {"categorymembers": []}}
        await client.get_category_members("Category:Assault BattleMechs")
        call_kwargs = mock_get.call_args.kwargs
        assert call_kwargs["cmtitle"] == "Category:Assault BattleMechs"


# ---------------------------------------------------------------------------
# get_page_properties
# ---------------------------------------------------------------------------


class TestGetPageProperties:
    async def test_success_returns_page_dict(self):
        client, mock_get = _make_client()
        mock_get.return_value = {
            "query": {"pages": [{"title": "Atlas", "pageid": 1, "categories": []}]}
        }
        page = await client.get_page_properties("Atlas", ["categories"])
        assert page["title"] == "Atlas"

    async def test_missing_page_raises(self):
        client, mock_get = _make_client()
        mock_get.return_value = {
            "query": {"pages": [{"title": "X", "missing": True}]}
        }
        with pytest.raises(RuntimeError, match="Page not found"):
            await client.get_page_properties("X", ["categories"])

    async def test_empty_pages_list_raises(self):
        client, mock_get = _make_client()
        mock_get.return_value = {"query": {"pages": []}}
        with pytest.raises(RuntimeError, match="No page data"):
            await client.get_page_properties("X", ["categories"])


# ---------------------------------------------------------------------------
# get_article
# ---------------------------------------------------------------------------


class TestGetArticle:
    async def test_success_returns_article_data(self):
        client, mock_get = _make_client()
        mock_get.return_value = {
            "parse": {
                "title": "Atlas",
                "pageid": 1,
                "wikitext": "{{InfoBoxBattleMech|mass=100}}",
                "categories": [{"category": "BattleMechs"}],
            }
        }
        article = await client.get_article("Atlas")
        assert isinstance(article, ArticleData)
        assert article.title == "Atlas"
        assert "InfoBoxBattleMech" in article.wikitext
        assert len(article.categories) == 1

    async def test_missing_parse_raises(self):
        client, mock_get = _make_client()
        mock_get.return_value = {}
        with pytest.raises(RuntimeError, match="Page not found"):
            await client.get_article("NonExistent")
