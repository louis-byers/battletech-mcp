"""Async MediaWiki API client for Sarna.net."""

import httpx

SARNA_API = "https://www.sarna.net/wiki/api.php"
DEFAULT_PARAMS = {"format": "json", "formatversion": "2"}


class SarnaClient:
    """Thin async wrapper around the Sarna.net MediaWiki REST API."""

    def __init__(self, timeout: float = 30.0) -> None:
        self._client = httpx.AsyncClient(
            base_url=SARNA_API,
            params=DEFAULT_PARAMS,
            timeout=timeout,
            headers={"User-Agent": "sarna-mcp/0.1 (BattleTech wiki MCP server)"},
        )

    async def get(self, **params: object) -> dict:
        """Issue a GET request; merges *params* with the default JSON params."""
        response = await self._client.get("", params=params)
        response.raise_for_status()
        return response.json()

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> "SarnaClient":
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()
