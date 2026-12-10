# -*- coding: utf-8 -*-
"""Jogos pelo IGDB (api-docs.igdb.com), gratuito para uso não comercial.

O IGDB é da Twitch: a autenticação usa o mesmo app do bot (BOT_CLIENT_ID e BOT_SECRET), com um
token de aplicativo (client credentials) que vale por volta de 60 dias e é renovado sozinho.
"""
import re
import time
from typing import Optional

from aiohttp import ClientSession

__all__ = ("IGDB",)


def _plain(text: str) -> str:
    """Nome sem pontuação, símbolos e maiúsculas, para comparar títulos."""
    return "".join(c for c in text.lower() if c.isalnum())

# lojas para o link do jogo, na ordem de preferência
STORES = (
    ("Steam", ("https://store.steampowered.com/app/",)),
    ("Epic", ("https://store.epicgames.com/", "https://www.epicgames.com/store/")),
    ("GOG", ("https://www.gog.com/",)),
    ("PlayStation", ("https://store.playstation.com/",)),
    ("Xbox", ("https://www.xbox.com/",)),
    ("Nintendo", ("https://www.nintendo.com/",)),
)

# tipos de jogo do IGDB: 0 jogo principal, 8 remake, 9 remaster (fora DLC, mods, edições...)
GAME_TYPES = "(0,8,9)"


class IGDB:
    def __init__(self, *, client_id: str, secret: str, session: ClientSession = None) -> None:
        self.client_id = client_id
        self.secret = secret
        self.session = session or ClientSession(raise_for_status=False)
        self.token: Optional[str] = None
        self.token_expires = 0.0

    async def close(self) -> None:
        await self.session.close()

    async def get_token(self, *, renew: bool = False) -> str:
        if self.token and not renew and time.time() < self.token_expires:
            return self.token
        async with self.session.post(
            "https://id.twitch.tv/oauth2/token",
            params={"client_id": self.client_id, "client_secret": self.secret, "grant_type": "client_credentials"},
        ) as response:
            response.raise_for_status()
            data = await response.json()
        self.token = data["access_token"]
        self.token_expires = time.time() + data.get("expires_in", 3600) - 300
        return self.token

    async def query(self, endpoint: str, body: str) -> list[dict]:
        for renew in (False, True):
            headers = {"Client-ID": self.client_id, "Authorization": f"Bearer {await self.get_token(renew=renew)}"}
            async with self.session.post(f"https://api.igdb.com/v4/{endpoint}", headers=headers, data=body) as response:
                if response.status == 401 and not renew:
                    continue  # token vencido ou revogado: pega outro e tenta de novo
                response.raise_for_status()
                return await response.json()
        return []

    async def releases(self, *, start: int, end: int, limit: int = 5) -> list[dict]:
        """Jogos lançados entre `start` e `end` (timestamps), os mais aguardados primeiro."""
        return await self.query(
            "games",
            f"fields name,first_release_date,hypes,url,websites.url; "
            f"where first_release_date >= {start} & first_release_date < {end} "
            f"& game_type = {GAME_TYPES} & version_parent = null; "
            f"sort hypes desc; limit {limit};",
        )

    async def top_rated(self, *, start: int, end: int, min_ratings: int, limit: int = 5) -> list[dict]:
        """Jogos lançados entre `start` e `end` com pelo menos `min_ratings` avaliações, pela nota (0 a 100)."""
        return await self.query(
            "games",
            f"fields name,first_release_date,total_rating,total_rating_count,url,websites.url; "
            f"where first_release_date >= {start} & first_release_date < {end} "
            f"& total_rating_count >= {min_ratings} & game_type = {GAME_TYPES} & version_parent = null; "
            f"sort total_rating desc; limit {limit};",
        )

    async def genres(self, name: str) -> list[str]:
        """Gêneros (em inglês, nomes do IGDB) do jogo com esse nome, ou [] se não achar."""
        safe = name.replace('"', "")
        games = await self.query("games", f'search "{safe}"; fields name,genres.name; limit 5;')
        wanted = _plain(name)
        for game in games:
            if _plain(game.get("name", "")) == wanted:
                return [g["name"] for g in game.get("genres", []) if g.get("name")]
        return []

    @staticmethod
    def steam_url(game: dict) -> str:
        """A página do jogo na Steam, quando o IGDB tem (vem em websites.url)."""
        for site in game.get("websites") or []:
            url = site.get("url", "") if isinstance(site, dict) else ""
            if url.startswith("https://store.steampowered.com/app/"):
                return url
        return ""

    @staticmethod
    def store(game: dict) -> tuple[str, str]:
        """(nome da loja, endereço) da primeira loja que o IGDB tem, na ordem de STORES; ("", "") se nenhuma."""
        urls = [site.get("url", "") for site in game.get("websites") or [] if isinstance(site, dict)]
        for name, prefixes in STORES:
            for url in urls:
                if any(url.startswith(prefix) for prefix in prefixes):
                    # PlayStation, Xbox e Nintendo têm a página em português
                    url = re.sub(r"^https://store\.playstation\.com/[a-z]{2}-[a-z]{2}/", "https://store.playstation.com/pt-br/", url)
                    url = re.sub(r"^https://www\.xbox\.com/[a-zA-Z]{2}-[a-zA-Z]{2}/", "https://www.xbox.com/pt-BR/", url)
                    url = re.sub(r"^https://www\.nintendo\.com/[a-z]{2}(-[a-z]{2})?/store/", "https://www.nintendo.com/pt-br/store/", url)
                    return name, url
        return "", ""
