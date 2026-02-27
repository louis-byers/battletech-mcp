#!/usr/bin/env python3
"""Quick smoke test for the MediaWikiClient.

Run with:
    python scripts/test_client.py

Exercises all public methods against the live Sarna.net API.
"""

import asyncio

from sarna_mcp.api.client import MediaWikiClient


async def main() -> None:
    async with MediaWikiClient() as client:
        # --- opensearch ---
        print("=== opensearch('Atlas') ===")
        titles = await client.opensearch("Atlas", limit=5)
        for t in titles:
            print(f"  {t}")

        # --- search ---
        print("\n=== search('Mad Cat') ===")
        results = await client.search("Mad Cat", limit=5)
        for r in results:
            print(f"  [{r.pageid}] {r.title}  ({r.wordcount} words)")

        # --- get_page_wikitext ---
        print("\n=== get_page_wikitext('Atlas') [first 300 chars] ===")
        wikitext = await client.get_page_wikitext("Atlas")
        print(wikitext[:300])

        # --- get_page ---
        print("\n=== get_page('Atlas') — categories ===")
        page = await client.get_page("Atlas")
        print(f"  title:   {page.title}")
        print(f"  pageid:  {page.pageid}")
        print(f"  html len:{len(page.html)}")
        print("  categories:")
        for cat in page.categories[:5]:
            print(f"    {cat.title}")

        # --- get_category_members ---
        print("\n=== get_category_members('BattleMechs', limit=5) ===")
        cat_result = await client.get_category_members("BattleMechs", limit=5)
        for m in cat_result.members:
            print(f"  {m.title}")
        print(f"  continue_from: {cat_result.continue_from!r}")

        # --- get_page_properties ---
        print("\n=== get_page_properties('Atlas', ['categories']) ===")
        props = await client.get_page_properties("Atlas", ["categories"])
        cats = props.get("categories", [])[:5]
        for c in cats:
            print(f"  {c}")


if __name__ == "__main__":
    asyncio.run(main())
