# -*- coding: utf-8 -*-
from braybotinho.services.gameinfo import GameInfo, brl


def test_brl():
    assert brl(49.99) == "R$ 49,99"
    assert brl(1234.5) == "R$ 1.234,50"
    assert brl(231, cents=False) == "R$ 231"


class FakeIGDB:
    async def genres(self, name):
        return ["Shooter", "Role-playing (RPG)", "Shooter", "Indie"]


async def test_falls_back_to_igdb_and_dollar(monkeypatch):
    info = GameInfo(igdb=FakeIGDB())

    async def no_steam(name):
        return None

    async def dollar():
        return 5.0

    monkeypatch.setattr(info, "steam", no_steam)
    monkeypatch.setattr(info, "dollar", dollar)
    result = await info.info("Jogo X", 10.0)
    await info.close()
    assert result == {"categorias": ["Tiro", "RPG", "Indie"], "reais": "≈ R$ 50", "valor": 50.0}


async def test_steam_price_wins(monkeypatch):
    info = GameInfo()

    async def steam(name):
        return {"categorias": ["Ação", "Aventura"], "centavos": 4999}

    monkeypatch.setattr(info, "steam", steam)
    result = await info.info("Jogo Y", 14.99)
    await info.close()
    assert result == {"categorias": ["Ação", "Aventura"], "reais": "R$ 49,99", "valor": 49.99}


async def test_store_url_keeps_other_links():
    info = GameInfo()
    assert await info.store_url("https://store.steampowered.com/app/1/") == "https://store.steampowered.com/app/1/"
    await info.close()


async def test_price_from_the_store_link(monkeypatch):
    info = GameInfo()
    seen = []

    async def steam_app(appid):
        seen.append(("steam", appid))
        return {"categorias": ["Ação"], "centavos": 4999}

    async def gog(name, slug):
        seen.append(("gog", slug))
        return {"categorias": ["RPG"], "centavos": 15999}

    monkeypatch.setattr(info, "steam_app", steam_app)
    monkeypatch.setattr(info, "gog", gog)
    assert (await info.info("A", 1, "https://store.steampowered.com/app/204450/X/"))["reais"] == "R$ 49,99"
    assert (await info.info("B", 1, "https://www.gog.com/en/game/the_witcher_3"))["reais"] == "R$ 159,99"
    await info.close()
    assert seen == [("steam", "204450"), ("gog", "the_witcher_3")]


def test_igdb_store_order_and_portuguese_pages():
    from braybotinho.services.igdb import IGDB

    game = {"websites": [
        {"url": "https://www.xbox.com/en-US/games/store/x/9ABC"},
        {"url": "https://store.epicgames.com/p/x-123"},
        {"url": "https://store.steampowered.com/app/1/X"},
    ]}
    assert IGDB.store(game) == ("Steam", "https://store.steampowered.com/app/1/X")
    assert IGDB.store({"websites": game["websites"][:1]}) == ("Xbox", "https://www.xbox.com/pt-BR/games/store/x/9ABC")
    assert IGDB.store({"websites": [{"url": "https://store.playstation.com/en-us/concept/10"}]}) == (
        "PlayStation", "https://store.playstation.com/pt-br/concept/10")
    assert IGDB.store({"websites": [{"url": "https://www.nintendo.com/us/store/products/z-switch-2/"}]}) == (
        "Nintendo", "https://www.nintendo.com/pt-br/store/products/z-switch-2/")
    assert IGDB.store({"websites": [{"url": "https://example.com"}]}) == ("", "")
