# -*- coding: utf-8 -*-
"""Fotos aleatórias de gatos pelo Cataas (cataas.com), gratuito e sem chave."""
from aiohttp import ClientSession

__all__ = ("Cataas",)


class Cataas:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    async def random_cat(self) -> str:
        """Link de uma foto aleatória de gato (sem GIFs, que a Twitch não mostra na prévia)."""
        for _ in range(3):
            async with self.session.get("https://cataas.com/cat", params={"json": "true"}) as response:
                data = await response.json(content_type=None)
            if data.get("mimetype") != "image/gif":
                break
        return f"https://cataas.com/cat/{data['id']}"
