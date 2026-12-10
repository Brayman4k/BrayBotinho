# -*- coding: utf-8 -*-
"""Status de servidores de Minecraft pelo mcstatus.io (gratuito, sem chave)."""
from aiohttp import ClientSession

__all__ = ("MinecraftStatus",)


class MinecraftStatus:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True, headers={"User-Agent": "BrayBotinho/1.0"})

    async def close(self) -> None:
        await self.session.close()

    async def status(self, host: str, edition: str = "java") -> dict:
        async with self.session.get(f"https://api.mcstatus.io/v2/status/{edition}/{host}") as response:
            return await response.json(content_type=None)
