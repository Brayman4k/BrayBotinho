# -*- coding: utf-8 -*-
"""Tabela do Brasileirão pela TheSportsDB, com a chave pública de teste ("123": só traz os 5 primeiros)."""
from aiohttp import ClientSession

__all__ = ("SportsDB", "BRASILEIRAO")

BRASILEIRAO = 4351  # id da Série A na TheSportsDB


class SportsDB:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    async def table(self, season: int, league: int = BRASILEIRAO) -> list[dict]:
        async with self.session.get(
            "https://www.thesportsdb.com/api/v1/json/123/lookuptable.php", params={"l": league, "s": season}
        ) as response:
            data = await response.json(content_type=None)
        return (data or {}).get("table") or []
