"""Async MediaWiki API client for Sarna.net."""

import asyncio
import time
from typing import Any

import httpx

from sarna_mcp.api.types import (
    ArticleData,
    CategoryMember,
    CategoryResult,
    PageCategory,
    PageContent,
    SearchResult,
)

SARNA_API = "https://www.sarna.net/wiki/api.php"
_USER_AGENT = "SarnaMCP/1.0 (BattleTech reference tool; contact@example.com)"
_DEFAULT_PARAMS: dict[str, str] = {"format": "json", "formatversion": "2"}
_RATE_LIMIT_SECS = 1.0  # max 1 request per second


class MediaWikiClient:
    """Async MediaWiki API client for Sarna.net.

    Use as an async context manager::

        async with MediaWikiClient() as client:
            results = await client.opensearch("Atlas")
    """

    def __init__(self, timeout: float = 15.0) -> None:
        self._client = httpx.AsyncClient(
            base_url=SARNA_API,
            params=_DEFAULT_PARAMS,
            timeout=timeout,
            headers={"User-Agent": _USER_AGENT},
            follow_redirects=True,
        )
        self._last_request_at: float = 0.0
        self._rate_lock = asyncio.Lock()

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> "MediaWikiClient":
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _get(self, **params: Any) -> dict[str, Any] | list[Any]:
        """Rate-limited GET; merges *params* with default JSON params.

        Returns the parsed JSON body, which is a ``dict`` for most actions
        and a ``list`` for ``action=opensearch``.
        """
        async with self._rate_lock:
            elapsed = time.monotonic() - self._last_request_at
            if elapsed < _RATE_LIMIT_SECS:
                await asyncio.sleep(_RATE_LIMIT_SECS - elapsed)
            try:
                response = await self._client.get("", params=params)
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                raise RuntimeError(
                    f"HTTP {exc.response.status_code} from Sarna API"
                ) from exc
            except httpx.RequestError as exc:
                raise RuntimeError(
                    f"Network error calling Sarna API: {exc}") from exc
            finally:
                self._last_request_at = time.monotonic()

        data = response.json()
        if isinstance(data, dict) and "error" in data:
            err = data["error"]
            raise RuntimeError(
                f"MediaWiki API error [{err.get('code', '?')}]: {err.get('info', err)}"
            )
        return data

    async def _paginate(self, max_pages: int = 5, **params: Any) -> list[dict[str, Any]]:
        """Collect raw API response dicts following MediaWiki `continue` tokens.

        Stops after *max_pages* round-trips to avoid runaway pagination.
        Each dict in the returned list is one full API response.
        """
        pages: list[dict[str, Any]] = []
        continuation: dict[str, Any] = {}
        for _ in range(max_pages):
            data = await self._get(**params, **continuation)
            assert isinstance(data, dict)
            pages.append(data)
            if "continue" not in data:
                break
            continuation = dict(data["continue"])
        return pages

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    async def search(self, query: str, limit: int = 10) -> list[SearchResult]:
        """Full-text search across Sarna wiki articles.

        Returns up to *limit* results ordered by relevance.
        """
        data = await self._get(
            action="query",
            list="search",
            srsearch=query,
            srlimit=limit,
            srnamespace=0,  # article namespace only
            srprop="snippet|size|wordcount",
        )
        assert isinstance(data, dict)
        raw_results: list[dict[str, Any]] = data.get(
            "query", {}).get("search", [])
        return [SearchResult(**r) for r in raw_results]

    async def get_page(self, title: str) -> PageContent:
        """Return parsed HTML + categories for *title*.

        Raises `RuntimeError` if the page does not exist.
        """
        data = await self._get(
            action="parse",
            page=title,
            prop="text|categories",
            disablelimitreport=1,
        )
        assert isinstance(data, dict)
        parse = data.get("parse")
        if not parse:
            raise RuntimeError(f"Page not found: {title!r}")

        categories = [
            PageCategory(ns=14, title=c["category"])
            for c in parse.get("categories", [])
        ]
        return PageContent(
            title=parse.get("title", title),
            pageid=parse.get("pageid", 0),
            html=parse.get("text", ""),
            categories=categories,
        )

    async def get_page_wikitext(self, title: str) -> str:
        """Return raw wikitext for *title*.

        Raises `RuntimeError` if the page does not exist.
        """
        data = await self._get(
            action="parse",
            page=title,
            prop="wikitext",
        )
        assert isinstance(data, dict)
        parse = data.get("parse")
        if not parse:
            raise RuntimeError(f"Page not found: {title!r}")
        return parse.get("wikitext", "")

    async def get_category_members(
        self,
        category: str,
        limit: int = 20,
        continue_from: str | None = None,
        cmtype: str = "page",
    ) -> CategoryResult:
        """List members of *category* (without the ``Category:`` prefix).

        *cmtype* controls what is returned: ``"page"`` for articles,
        ``"subcat"`` for subcategories, ``"file"`` for files, or a
        pipe-separated combination (e.g. ``"page|subcat"``).

        Pass the returned ``continue_from`` token back to fetch the next page.
        """
        # Ensure the canonical Category: prefix
        cm_title = (
            category if category.startswith(
                "Category:") else f"Category:{category}"
        )
        params: dict[str, Any] = {
            "action": "query",
            "list": "categorymembers",
            "cmtitle": cm_title,
            "cmlimit": limit,
            "cmprop": "title|ids",
            "cmtype": cmtype,
        }
        if continue_from is not None:
            params["cmcontinue"] = continue_from

        data = await self._get(**params)
        assert isinstance(data, dict)
        members = [
            CategoryMember(**m)
            for m in data.get("query", {}).get("categorymembers", [])
        ]
        next_token: str | None = data.get("continue", {}).get("cmcontinue")
        return CategoryResult(members=members, continue_from=next_token)

    async def get_page_properties(self, title: str, props: list[str]) -> dict[str, Any]:
        """Fetch arbitrary page *props* (e.g. ``["categories", "links", "images"]``).

        Returns the raw ``query.pages[0]`` dict for flexibility.
        """
        data = await self._get(
            action="query",
            prop="|".join(props),
            titles=title,
        )
        assert isinstance(data, dict)
        # formatversion=2: pages is a list, not a dict keyed by pageid
        pages: list[dict[str, Any]] = data.get("query", {}).get("pages", [])
        if not pages:
            raise RuntimeError(f"No page data returned for {title!r}")
        page = pages[0]
        if page.get("missing") is True or page.get("missing") == "":
            raise RuntimeError(f"Page not found: {title!r}")
        return page

    async def opensearch(self, query: str, limit: int = 10) -> list[str]:
        """Autocomplete-style title search.

        Returns a list of article titles that match *query*.
        """
        data = await self._get(
            action="opensearch",
            search=query,
            limit=limit,
            namespace=0,
        )
        # Response: [query, [titles], [descriptions], [urls]]
        if isinstance(data, list) and len(data) >= 2:
            return list(data[1])
        return []

    async def get_article(self, title: str) -> ArticleData:
        """Return wikitext + categories for *title* in one API round-trip.

        Prefer this over calling ``get_page_wikitext`` + ``get_page``
        separately when you need both.
        """
        data = await self._get(
            action="parse",
            page=title,
            prop="wikitext|categories",
        )
        assert isinstance(data, dict)
        parse = data.get("parse")
        if not parse:
            raise RuntimeError(f"Page not found: {title!r}")
        categories = [
            PageCategory(ns=14, title=c["category"])
            for c in parse.get("categories", [])
        ]
        return ArticleData(
            title=parse.get("title", title),
            wikitext=parse.get("wikitext", ""),
            categories=categories,
        )
