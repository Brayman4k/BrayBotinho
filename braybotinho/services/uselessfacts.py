# -*- coding: utf-8 -*-
"""Curiosidades aleatórias do uselessfacts.jsph.pl (gratuito, sem chave). Os fatos vêm em inglês."""
from aiohttp import ClientSession

__all__ = ("UselessFacts",)


class UselessFacts:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True, headers={"User-Agent": "BrayBotinho/1.0"})

    async def close(self) -> None:
        await self.session.close()

    async def random(self) -> str:
        async with self.session.get("https://uselessfacts.jsph.pl/api/v2/facts/random", params={"language": "en"}) as response:
            data = await response.json(content_type=None)
        return " ".join(data["text"].split())
