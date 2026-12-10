# -*- coding: utf-8 -*-
"""Músicas pelo Deezer (api.deezer.com), gratuito e sem chave. O ranking é o do país de quem pede (o Brasil)."""
from typing import Optional

from aiohttp import ClientSession

__all__ = ("Deezer",)


class Deezer:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    async def get(self, path: str, **params) -> dict:
        async with self.session.get(f"https://api.deezer.com/{path}", params=params) as response:
            return await response.json(content_type=None)

    async def chart(self, limit: int = 5) -> list[dict]:
        return (await self.get("chart/0/tracks", limit=limit)).get("data") or []

    async def playlist(self, playlist_id: int, limit: int = 5) -> list[dict]:
        """Músicas de uma playlist (as listas "Top <país>" da conta Deezer Charts)."""
        return (await self.get(f"playlist/{playlist_id}/tracks", limit=limit)).get("data") or []

    async def search(self, query: str) -> Optional[dict]:
        tracks = (await self.get("search", q=query, limit=1)).get("data") or []
        return tracks[0] if tracks else None
