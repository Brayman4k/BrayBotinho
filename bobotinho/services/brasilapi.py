# -*- coding: utf-8 -*-
"""Feriados nacionais e DDDs pela BrasilAPI (brasilapi.com.br), gratuita e sem chave."""
from datetime import date
from typing import Optional

from aiohttp import ClientResponseError, ClientSession

__all__ = ("BrasilAPI",)


class BrasilAPI:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)
        self.holidays_cache: dict[int, list[dict]] = {}

    async def close(self) -> None:
        await self.session.close()

    async def holidays(self, year: int) -> list[dict]:
        """Feriados nacionais do ano: [{"date": date, "name": str, "weekday": str}, ...] (fica em cache)."""
        if year not in self.holidays_cache:
            async with self.session.get(f"https://brasilapi.com.br/api/feriados/v1/{year}") as response:
                data = await response.json()
            self.holidays_cache[year] = [
                {"date": date.fromisoformat(item["date"]), "name": item["name"], "weekday": item.get("weekday", "")}
                for item in data
            ]
        return self.holidays_cache[year]

    async def next_holidays(self, today: date, limit: int = 3) -> list[dict]:
        """Os próximos feriados a partir de `today` (inclusive), olhando também o ano seguinte."""
        upcoming = [h for h in await self.holidays(today.year) if h["date"] >= today]
        if len(upcoming) < limit:
            upcoming += await self.holidays(today.year + 1)
        return sorted(upcoming, key=lambda h: h["date"])[:limit]

    async def ddd(self, code: str) -> Optional[dict]:
        """{"state": "SP", "cities": [...]} do DDD, ou None se ele não existir."""
        try:
            async with self.session.get(f"https://brasilapi.com.br/api/ddd/v1/{code}") as response:
                return await response.json()
        except ClientResponseError as error:
            if error.status in (400, 404):
                return None
            raise
