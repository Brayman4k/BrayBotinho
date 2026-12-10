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
