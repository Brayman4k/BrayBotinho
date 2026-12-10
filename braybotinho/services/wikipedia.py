# -*- coding: utf-8 -*-
"""Resumos e "neste dia" da Wikipédia em português, gratuitos e sem chave."""
import random
from datetime import date
from typing import Optional
from urllib.parse import quote

from aiohttp import ClientSession

__all__ = ("Wikipedia",)

class Wikipedia:
    def __init__(self, *, contact: str, session: ClientSession = None) -> None:
        # a política de robôs da Wikimedia exige um contato (link ou e-mail) no User-Agent
        headers = {"User-Agent": f"BrayBotinho/1.0 ({contact}) aiohttp"}
        self.session = session or ClientSession(raise_for_status=True, headers=headers)

    async def close(self) -> None:
        await self.session.close()

    async def search_title(self, query: str) -> Optional[str]:
        async with self.session.get(
            "https://pt.wikipedia.org/w/api.php",
            params={"action": "query", "list": "search", "srsearch": query, "srlimit": 1, "format": "json"},
        ) as response:
            results = (await response.json())["query"]["search"]
        return results[0]["title"] if results else None

    async def summary(self, query: str) -> Optional[dict]:
        """{"title", "extract", "url", "ambiguous"} do artigo que melhor combina com `query`."""
        title = await self.search_title(query)
        if not title:
            return None
        async with self.session.get(
            f"https://pt.wikipedia.org/api/rest_v1/page/summary/{quote(title.replace(' ', '_'), safe='')}"
        ) as response:
            data = await response.json()
        return {
            "title": data.get("title", title),
            "extract": data.get("extract", ""),
            "url": f"https://pt.wikipedia.org/wiki/{quote(title.replace(' ', '_'), safe='()_,')}",
            "ambiguous": data.get("type") == "disambiguation",
        }

    async def on_this_day(self, day: date) -> Optional[dict]:
        """Um acontecimento aleatório que foi em `day` (dia e mês): {"year", "text"}."""
        async with self.session.get(
            f"https://api.wikimedia.org/feed/v1/wikipedia/pt/onthisday/events/{day:%m}/{day:%d}"
        ) as response:
            events = (await response.json()).get("events") or []
        return random.choice(events) if events else None
