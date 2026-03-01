"""Smoke test: calls each MediaWikiClient method against the live Sarna API.

Run with:
    python tests/smoke_test.py

Each test prints PASS / FAIL and exits with a non-zero code if any check fails.
A 1-second rate-limit delay is enforced by the client itself, so no manual
sleep is needed between calls.
"""

import asyncio
import sys
import traceback

from sarna_mcp.api.client import MediaWikiClient
from sarna_mcp.api.types import (
    ArticleData,
    CategoryMember,
    CategoryResult,
    PageCategory,
    PageContent,
    SearchResult,
)

# Make sure the package is importable when run from the repo root.
sys.path.insert(0, "src")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_failures: list[str] = []


def _ok(name: str, detail: str = "") -> None:
    suffix = f"  ({detail})" if detail else ""
    print(f"  PASS  {name}{suffix}")


def _fail(name: str, reason: str) -> None:
    _failures.append(name)
    print(f"  FAIL  {name}")
    for line in reason.splitlines():
        print(f"        {line}")


def _section(title: str) -> None:
    bar = "-" * 60
    print(f"\n{bar}\n{title}\n{bar}")


# ---------------------------------------------------------------------------
# Individual checks
# ---------------------------------------------------------------------------


async def check_search(client: MediaWikiClient) -> None:
    _section("client.search()")
    results = await client.search("Atlas BattleMech", limit=5)

    if not isinstance(results, list):
        _fail("returns list", f"got {type(results)}")
        return
    _ok("returns list", f"{len(results)} items")

    if not results:
        _fail("non-empty results", "got empty list")
        return
    _ok("non-empty results")

    first = results[0]
    if not isinstance(first, SearchResult):
        _fail("items are SearchResult", f"got {type(first)}")
        return
    _ok("items are SearchResult")

    if not first.title:
        _fail("title non-empty", "empty title on first result")
    else:
        _ok("title non-empty", repr(first.title))

    atlas_titles = [r.title for r in results if "Atlas" in r.title]
    if atlas_titles:
        _ok("'Atlas' in results", repr(atlas_titles[0]))
    else:
        _fail("'Atlas' in results", f"titles: {[r.title for r in results]}")


async def check_opensearch(client: MediaWikiClient) -> None:
    _section("client.opensearch()")
    titles = await client.opensearch("Atlas", limit=5)

    if not isinstance(titles, list):
        _fail("returns list", f"got {type(titles)}")
        return
    _ok("returns list", f"{len(titles)} items")

    if not titles:
        _fail("non-empty results", "got empty list")
        return
    _ok("non-empty results")

    if not all(isinstance(t, str) for t in titles):
        _fail("items are str", "some items are not strings")
    else:
        _ok("items are str")

    atlas_found = any("Atlas" in t for t in titles)
    if atlas_found:
        _ok("'Atlas' in suggestions", repr(titles[0]))
    else:
        _fail("'Atlas' in suggestions", f"titles: {titles}")


async def check_get_page(client: MediaWikiClient) -> None:
    _section("client.get_page()")
    page = await client.get_page("Atlas")

    if not isinstance(page, PageContent):
        _fail("returns PageContent", f"got {type(page)}")
        return
    _ok("returns PageContent")

    if not page.title:
        _fail("title non-empty", "empty title")
    else:
        _ok("title non-empty", repr(page.title))

    if not page.html:
        _fail("html non-empty", "empty HTML body")
    else:
        _ok("html non-empty", f"{len(page.html)} chars")

    if not isinstance(page.categories, list):
        _fail("categories is list", f"got {type(page.categories)}")
    elif not page.categories:
        _fail("categories non-empty", "no categories returned")
    else:
        _ok("categories non-empty", f"{len(page.categories)} categories")
        if not isinstance(page.categories[0], PageCategory):
            _fail("category items are PageCategory",
                  f"got {type(page.categories[0])}")
        else:
            _ok("category items are PageCategory")


async def check_get_page_wikitext(client: MediaWikiClient) -> None:
    _section("client.get_page_wikitext()")
    wikitext = await client.get_page_wikitext("Atlas")

    if not isinstance(wikitext, str):
        _fail("returns str", f"got {type(wikitext)}")
        return
    _ok("returns str")

    if not wikitext:
        _fail("wikitext non-empty", "empty string returned")
    else:
        _ok("wikitext non-empty", f"{len(wikitext)} chars")

    if "InfoBoxBattleMech" in wikitext or "infobox" in wikitext.lower():
        _ok("contains infobox template")
    else:
        _fail("contains infobox template", "no infobox found in wikitext")


async def check_get_category_members(client: MediaWikiClient) -> None:
    _section("client.get_category_members()")
    result = await client.get_category_members("Assault BattleMechs", limit=10)

    if not isinstance(result, CategoryResult):
        _fail("returns CategoryResult", f"got {type(result)}")
        return
    _ok("returns CategoryResult")

    if not isinstance(result.members, list):
        _fail("members is list", f"got {type(result.members)}")
    elif not result.members:
        _fail("members non-empty", "no members returned")
    else:
        _ok("members non-empty", f"{len(result.members)} members")

        first = result.members[0]
        if not isinstance(first, CategoryMember):
            _fail("member items are CategoryMember", f"got {type(first)}")
        else:
            _ok("member items are CategoryMember", repr(first.title))

    # continue_from may or may not be set depending on category size
    _ok("continue_from field present", repr(result.continue_from))


async def check_get_page_properties(client: MediaWikiClient) -> None:
    _section("client.get_page_properties()")
    props = await client.get_page_properties("Atlas", ["categories", "links"])

    if not isinstance(props, dict):
        _fail("returns dict", f"got {type(props)}")
        return
    _ok("returns dict")

    if "title" not in props:
        _fail("'title' key present", f"keys: {list(props.keys())}")
    else:
        _ok("'title' key present", repr(props["title"]))

    if "categories" in props:
        cats = props["categories"]
        if isinstance(cats, list) and cats:
            _ok("categories list non-empty",
                f"{len(cats)} items, first: {cats[0]}")
        else:
            _fail("categories list non-empty", f"got {cats!r}")
    else:
        _fail("'categories' key present", f"keys: {list(props.keys())}")


async def check_get_article(client: MediaWikiClient) -> None:
    _section("client.get_article()")
    article = await client.get_article("Atlas")

    if not isinstance(article, ArticleData):
        _fail("returns ArticleData", f"got {type(article)}")
        return
    _ok("returns ArticleData")

    if not article.title:
        _fail("title non-empty", "empty title")
    else:
        _ok("title non-empty", repr(article.title))

    if not article.wikitext:
        _fail("wikitext non-empty", "empty wikitext")
    else:
        _ok("wikitext non-empty", f"{len(article.wikitext)} chars")

    if not isinstance(article.categories, list):
        _fail("categories is list", f"got {type(article.categories)}")
    elif not article.categories:
        _fail("categories non-empty", "no categories returned")
    else:
        _ok("categories non-empty", f"{len(article.categories)} categories")


# ---------------------------------------------------------------------------
# Error handling checks
# ---------------------------------------------------------------------------


async def check_error_handling(client: MediaWikiClient) -> None:
    _section("Error handling (non-existent page)")
    try:
        await client.get_page("XYZZY_NONEXISTENT_PAGE_98765")
        _fail("raises RuntimeError for missing page", "no exception was raised")
    except RuntimeError as exc:
        _ok("raises RuntimeError for missing page", str(exc)[:60])
    except Exception as exc:
        _fail(
            "raises RuntimeError for missing page",
            f"wrong exception type: {type(exc).__name__}: {exc}",
        )


# ---------------------------------------------------------------------------
# Main runner
# ---------------------------------------------------------------------------


async def main() -> None:
    print("Sarna MCP — Smoke Test")
    print("=" * 60)
    print("Connecting to https://www.sarna.net/wiki/api.php …\n")

    async with MediaWikiClient() as client:
        try:
            await check_search(client)
            await check_opensearch(client)
            await check_get_page(client)
            await check_get_page_wikitext(client)
            await check_get_category_members(client)
            await check_get_page_properties(client)
            await check_get_article(client)
            await check_error_handling(client)
        except Exception:
            print("\nUnexpected exception during smoke test:")
            traceback.print_exc()
            sys.exit(2)

    print("\n" + "=" * 60)
    total_checks = 8  # approximate lower bound
    if _failures:
        print(f"FAILED: {len(_failures)} check(s) failed:")
        for name in _failures:
            print(f"  - {name}")
        sys.exit(1)
    else:
        print("All checks passed.")
        sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())
