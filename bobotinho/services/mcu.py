# -*- coding: utf-8 -*-
"""Próximo filme ou série da Marvel pelo whenisthenextmcufilm.com, gratuito e sem chave."""
from aiohttp import ClientSession

__all__ = ("MCU",)


class MCU:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    async def next(self) -> dict:
        """{"title", "release_date", "days_until", "type", "id" (do TMDB), "following_production": {...}}"""
        async with self.session.get("https://www.whenisthenextmcufilm.com/api") as response:
            return await response.json(content_type=None)
