# -*- coding: utf-8 -*-
"""Categorias e preço em reais de um jogo, para a página de jogos grátis.

Na ordem: a loja do próprio link (Steam pelo número do jogo, ou GOG pelo catálogo, as duas com preço
oficial em reais e sem chave); a Steam do Brasil buscando pelo nome; e, por fim, os gêneros do IGDB
(traduzidos) com o preço em dólar convertido pela cotação do dia (Frankfurter ou ExchangeRate-API,
sem chave), marcado como aproximado. A Epic bloqueia acesso automático à loja, então jogos dela só
têm preço em reais quando também estão na Steam com o mesmo nome.
"""
import re
from typing import Optional

from aiohttp import ClientSession, ClientTimeout

__all__ = ("GameInfo", "IGDB_GENRES")

# gêneros do IGDB em português (os nomes que a Steam usa, quando existem)
IGDB_GENRES = {
    "Adventure": "Aventura", "Arcade": "Arcade", "Card & Board Game": "Cartas e tabuleiro",
    "Fighting": "Luta", "Hack and slash/Beat 'em up": "Hack and slash", "Indie": "Indie", "MOBA": "MOBA",
    "Music": "Música", "Pinball": "Pinball", "Platform": "Plataforma", "Point-and-click": "Point and click",
    "Puzzle": "Quebra-cabeça", "Quiz/Trivia": "Perguntas", "Racing": "Corrida", "Real Time Strategy (RTS)": "Estratégia",
    "Role-playing (RPG)": "RPG", "Shooter": "Tiro", "Simulator": "Simulação", "Sport": "Esportes",
    "Strategy": "Estratégia", "Tactical": "Tático", "Turn-based strategy (TBS)": "Estratégia por turnos",
    "Visual Novel": "Visual novel",
    # nomes da GOG
    "Action": "Ação", "Role-playing": "RPG", "Shooter": "Tiro", "Racing": "Corrida", "Sports": "Esportes",
    "Simulation": "Simulação", "Fantasy": "Fantasia", "Horror": "Terror", "Survival": "Sobrevivência",
    "Platformer": "Plataforma", "Open World": "Mundo aberto", "Sci-fi": "Ficção científica",
}
# categorias da Steam que não dizem que tipo de jogo é
STEAM_SKIP = {"Gratuito para jogar", "Acesso antecipado", "Free to Play", "Early Access"}


def plain(text: str) -> str:
    return "".join(c for c in text.lower() if c.isalnum())


class GameInfo:
    def __init__(self, *, igdb=None, session: ClientSession = None) -> None:
        self.igdb = igdb
        self.session = session or ClientSession(timeout=ClientTimeout(total=20))
        self._cache: dict[str, dict] = {}
        self._rate: Optional[float] = None

    async def close(self) -> None:
        await self.session.close()

    async def _json(self, url: str, **params) -> dict:
        async with self.session.get(url, params=params) as response:
            response.raise_for_status()
            return await response.json(content_type=None)

    async def dollar(self) -> Optional[float]:
        """Cotação do dólar em reais (uma vez por execução)."""
        if self._rate is None:
            self._rate = 0.0
            # Frankfurter (Banco Central Europeu) e, se falhar, ExchangeRate-API: as duas sem chave
            sources = (
                ("https://api.frankfurter.dev/v1/latest?base=USD&symbols=BRL", lambda d: d["rates"]["BRL"]),
                ("https://open.er-api.com/v6/latest/USD", lambda d: d["rates"]["BRL"]),
            )
            for url, read in sources:
                try:
                    self._rate = float(read(await self._json(url)))
                    break
                except Exception:
                    continue
        return self._rate or None

    async def steam(self, name: str) -> Optional[dict]:
        """{"categorias": [...], "centavos": preço cheio em reais} do jogo de mesmo nome na Steam."""
        found = await self._json("https://store.steampowered.com/api/storesearch/", term=name, cc="br", l="brazilian")
        app = next((i for i in found.get("items", []) if i.get("type") == "app" and plain(i.get("name", "")) == plain(name)), None)
        if not app:
            return None
        details = await self._json(
            "https://store.steampowered.com/api/appdetails", appids=app["id"], cc="br", l="brazilian", filters="price_overview,genres"
        )
        data = (details.get(str(app["id"])) or {}).get("data") or {}
        price = data.get("price_overview") or app.get("price") or {}
        return {
            "categorias": [g["description"] for g in data.get("genres", []) if g.get("description") not in STEAM_SKIP],
            "centavos": price.get("initial") if price.get("currency", "BRL") == "BRL" else None,
        }

    async def store_url(self, url: str) -> str:
        """Endereço da loja (ou do sorteio) para onde o link do GamerPower leva; o próprio link se falhar."""
        if not url.startswith("https://www.gamerpower.com/open/"):
            return url
        try:
            async with self.session.get(url, allow_redirects=False) as response:
                target = response.headers.get("Location", "")
        except Exception:
            return url
        return target if target.startswith("https://") else url

    async def steam_app(self, appid: str) -> Optional[dict]:
        """Mesmo formato de steam(), pelo número do jogo na Steam."""
        details = await self._json(
            "https://store.steampowered.com/api/appdetails", appids=appid, cc="br", l="brazilian", filters="price_overview,genres"
        )
        data = (details.get(str(appid)) or {}).get("data") or {}
        if not data:
            return None
        price = data.get("price_overview") or {}
        return {
            "categorias": [g["description"] for g in data.get("genres", []) if g.get("description") not in STEAM_SKIP],
            "centavos": price.get("initial") if price.get("currency") == "BRL" else None,
        }

    async def gog(self, name: str, slug: str) -> Optional[dict]:
        """Mesmo formato de steam(), pelo catálogo da GOG (preço cheio em reais)."""
        found = await self._json(
            "https://catalog.gog.com/v1/catalog", query=f"like:{name}", limit=10, countryCode="BR", currencyCode="BRL", locale="en-US"
        )
        for product in found.get("products", []):
            if product.get("slug") == slug or plain(product.get("title", "")) == plain(name):
                base = ((product.get("price") or {}).get("baseMoney") or {})
                cents = round(float(base["amount"]) * 100) if base.get("currency") == "BRL" and base.get("amount") else None
                genres = [IGDB_GENRES.get(g["name"], g["name"]) for g in product.get("genres", []) if g.get("name")]
                return {"categorias": genres, "centavos": cents}
        return None

    async def from_link(self, name: str, link: str) -> Optional[dict]:
        if match := re.match(r"https://store\.steampowered\.com/app/(\d+)", link):
            return await self.steam_app(match.group(1))
        if match := re.match(r"https://www\.gog\.com/(?:[a-z]{2}/)?game/([\w-]+)", link):
            return await self.gog(name, match.group(1))
        return None

    async def info(self, name: str, usd: float, link: str = "") -> dict:
        """{"categorias": [...], "reais": "R$ 49,99" ou "≈ R$ 230", "valor": reais para ordenar}."""
        if name in self._cache:
            return self._cache[name]
        result = {"categorias": [], "reais": "", "valor": 0.0}
        steam = None
        for lookup in (lambda: self.from_link(name, link), lambda: self.steam(name)):
            try:
                steam = await lookup()
            except Exception:
                steam = None
            if steam and (steam["centavos"] or steam["categorias"]):
                break
        if steam:
            result["categorias"] = steam["categorias"][:3]
            if steam["centavos"]:
                result["valor"] = steam["centavos"] / 100
                result["reais"] = brl(steam["centavos"] / 100)
        if not result["categorias"] and self.igdb:
            try:
                genres = await self.igdb.genres(name)
            except Exception:
                genres = []
            seen = []
            for g in genres:
                pt = IGDB_GENRES.get(g, g)
                if pt not in seen:
                    seen.append(pt)
            result["categorias"] = seen[:3]
        if not result["reais"] and usd:
            rate = await self.dollar()
            if rate:
                result["valor"] = usd * rate
                result["reais"] = "≈ " + brl(round(usd * rate), cents=False)
        self._cache[name] = result
        return result


def brl(value: float, *, cents: bool = True) -> str:
    text = f"{value:,.2f}" if cents else f"{value:,.0f}"
    return "R$ " + text.replace(",", "X").replace(".", ",").replace("X", ".")
