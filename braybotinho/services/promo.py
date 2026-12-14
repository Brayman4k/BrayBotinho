# -*- coding: utf-8 -*-
"""Oferta atual do canal de promoções (bot de promoções, só o dono do bot usa)."""
from aiohttp import ClientSession, ClientTimeout

__all__ = ("Promo",)


class Promo:
    def __init__(self, base_url: str, session: ClientSession = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    async def current(self) -> dict | None:
        """A oferta mais recente (últimas 48 h); None se não há, se deu erro ou passou de 5 s."""
        try:
            async with self.session.get(f"{self.base_url}/oferta-atual", timeout=ClientTimeout(total=5)) as response:
                if response.status != 200:
                    return None
                data = await response.json(content_type=None)
        except Exception:
            return None
        return data if isinstance(data, dict) else None
