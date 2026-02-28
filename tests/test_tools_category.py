"""Unit tests for sarna_mcp.tools.category — wiki client and Context are mocked."""

import json
from unittest.mock import AsyncMock, MagicMock

from sarna_mcp.api.types import CategoryMember, CategoryResult
from sarna_mcp.tools.category import (
    sarna_get_subcategories,
    sarna_list_category,
    sarna_page_categories,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_ctx(wiki: AsyncMock) -> MagicMock:
    ctx = MagicMock()
    ctx.request_context.lifespan_context = {"wiki": wiki}
    return ctx


def _category_result(
    titles: list[str], continue_from: str | None = None
) -> CategoryResult:
    members = [CategoryMember(title=t, ns=0, pageid=i)
               for i, t in enumerate(titles, 1)]
    return CategoryResult(members=members, continue_from=continue_from)


# ---------------------------------------------------------------------------
# sarna_list_category
# ---------------------------------------------------------------------------


class TestSarnaListCategory:
    async def test_success_markdown(self):
        wiki = AsyncMock()
        wiki.get_category_members.return_value = _category_result(
            ["Atlas", "Banshee"])
        result = await sarna_list_category("Assault BattleMechs", ctx=_make_ctx(wiki))
        assert "Atlas" in result
        assert "Banshee" in result

    async def test_success_json(self):
        wiki = AsyncMock()
        wiki.get_category_members.return_value = _category_result(
            ["Atlas", "Banshee"])
        result = await sarna_list_category(
            "Assault BattleMechs", output_format="json", ctx=_make_ctx(wiki)
        )
        data = json.loads(result)
        assert data["category"] == "Assault BattleMechs"
        assert "Atlas" in data["members"]
        assert data["count"] == 2

    async def test_empty_members_markdown(self):
        wiki = AsyncMock()
        wiki.get_category_members.return_value = _category_result([])
        result = await sarna_list_category("EmptyCat", ctx=_make_ctx(wiki))
        assert "No pages" in result

    async def test_empty_members_json(self):
        wiki = AsyncMock()
        wiki.get_category_members.return_value = _category_result([])
        result = await sarna_list_category(
            "EmptyCat", output_format="json", ctx=_make_ctx(wiki)
        )
        data = json.loads(result)
        assert data["members"] == []

    async def test_continue_token_shown_in_markdown(self):
        wiki = AsyncMock()
        wiki.get_category_members.return_value = _category_result(
            ["Atlas"], continue_from="tok123"
        )
        result = await sarna_list_category("BattleMechs", ctx=_make_ctx(wiki))
        assert "tok123" in result
        assert "has_more" in result

    async def test_error_returns_error_string(self):
        wiki = AsyncMock()
        wiki.get_category_members.side_effect = RuntimeError("API error")
        result = await sarna_list_category("BrokenCat", ctx=_make_ctx(wiki))
        assert "Could not list" in result or "error" in result.lower()


# ---------------------------------------------------------------------------
# sarna_get_subcategories
# ---------------------------------------------------------------------------


class TestSarnaGetSubcategories:
    async def test_success_markdown_strips_prefix(self):
        wiki = AsyncMock()
        wiki.get_category_members.return_value = _category_result(
            ["Category:Assault BattleMechs", "Category:Medium BattleMechs"]
        )
        result = await sarna_get_subcategories("BattleMechs", ctx=_make_ctx(wiki))
        assert "Assault BattleMechs" in result
        assert "Category:" not in result

    async def test_success_json(self):
        wiki = AsyncMock()
        wiki.get_category_members.return_value = _category_result(
            ["Category:Assault BattleMechs"]
        )
        result = await sarna_get_subcategories(
            "BattleMechs", output_format="json", ctx=_make_ctx(wiki)
        )
        data = json.loads(result)
        assert "Assault BattleMechs" in data["subcategories"]
        assert data["count"] == 1

    async def test_empty_subcategories_markdown(self):
        wiki = AsyncMock()
        wiki.get_category_members.return_value = _category_result([])
        result = await sarna_get_subcategories("LeafCat", ctx=_make_ctx(wiki))
        assert "No subcategories" in result

    async def test_error_returns_error_string(self):
        wiki = AsyncMock()
        wiki.get_category_members.side_effect = RuntimeError("broken")
        result = await sarna_get_subcategories("BrokenCat", ctx=_make_ctx(wiki))
        assert "Could not" in result or "error" in result.lower()


# ---------------------------------------------------------------------------
# sarna_page_categories
# ---------------------------------------------------------------------------


class TestSarnaPageCategories:
    async def test_success_markdown(self):
        wiki = AsyncMock()
        wiki.get_page_properties.return_value = {
            "title": "Atlas",
            "categories": [
                {"title": "Category:BattleMechs"},
                {"title": "Category:Assault BattleMechs"},
            ],
        }
        result = await sarna_page_categories("Atlas", ctx=_make_ctx(wiki))
        assert "BattleMechs" in result
        assert "Assault BattleMechs" in result

    async def test_success_json(self):
        wiki = AsyncMock()
        wiki.get_page_properties.return_value = {
            "title": "Atlas",
            "categories": [{"title": "Category:BattleMechs"}],
        }
        result = await sarna_page_categories(
            "Atlas", output_format="json", ctx=_make_ctx(wiki)
        )
        data = json.loads(result)
        assert data["page"] == "Atlas"
        assert "BattleMechs" in data["categories"]

    async def test_no_categories_markdown(self):
        wiki = AsyncMock()
        wiki.get_page_properties.return_value = {
            "title": "Atlas", "categories": []}
        result = await sarna_page_categories("Atlas", ctx=_make_ctx(wiki))
        assert "no visible categories" in result.lower() or "no" in result.lower()

    async def test_error_returns_error_string(self):
        wiki = AsyncMock()
        wiki.get_page_properties.side_effect = RuntimeError("Page not found")
        result = await sarna_page_categories("NonExistent", ctx=_make_ctx(wiki))
        assert "Could not retrieve" in result or "error" in result.lower()
