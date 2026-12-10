# -*- coding: utf-8 -*-
"""Jogos de graça (Steam, Epic, GOG...) pelo GamerPower, gratuito e sem chave."""
import re

from aiohttp import ClientSession

__all__ = ("GamerPower", "PLATFORMS")

# nome no comando -> (filtro do GamerPower, nome curto para o chat)
PLATFORMS = {
    "": ("epic-games-store.steam.gog", ""),  # padrão: as lojas grandes de PC
    "steam": ("steam", "Steam"),
    "epic": ("epic-games-store", "Epic"),
    "gog": ("gog", "GOG"),
    "itch": ("itchio", "itch.io"),
    "pc": ("pc", ""),
    "mobile": ("android.ios", "celular"),
    "celular": ("android.ios", "celular"),
    "console": ("ps4.ps5.xbox-one.xbox-series-xs.switch", "console"),
    "todos": ("", ""),
}

# "Julai (Epic Games) Giveaway" -> ("Julai", "Epic Games")
TITLE = re.compile(r"^(?P<name>.*?)\s*\((?P<store>[^)]*)\)\s*(?:Key\s+)?Giveaway\s*$", re.IGNORECASE)
SHORT_STORE = {"Epic Games": "Epic", "Steam": "Steam", "GOG": "GOG", "itch.io": "itch.io", "IndieGala": "IndieGala"}


class GamerPower:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    @staticmethod
    def split_title(title: str) -> tuple[str, str]:
        match = TITLE.match(title)
        if not match:
            return title.removesuffix(" Giveaway"), ""
        return match["name"], SHORT_STORE.get(match["store"], match["store"])

    async def giveaways(self, platform: str = "", limit: int = 5) -> list[dict]:
        """Jogos completos (não DLC) que estão de graça agora, os mais populares primeiro."""
        params = {"type": "game", "sort-by": "popularity"}
        if platform:
            url = "https://www.gamerpower.com/api/filter"
            params["platform"] = platform
        else:
            url = "https://www.gamerpower.com/api/giveaways"
        async with self.session.get(url, params=params) as response:
            data = await response.json(content_type=None)
        if not isinstance(data, list):  # sem resultados vem {"status": 0, ...}
            return []
        return [game for game in data if game.get("status", "Active") == "Active"][:limit]
