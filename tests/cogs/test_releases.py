# -*- coding: utf-8 -*-
from tests.conftest import run


async def test_free_games_link_to_the_site(bot, http, monkeypatch):
    from braybotinho import config

    http.add("gamerpower.com/api/filter", [
        {"title": "Zi (Epic Games) Giveaway", "worth": "$8.99", "end_date": "2026-12-14 23:59:00", "status": "Active"},
    ])
    plain = (await run(bot, "jogosgratis", platform="epic"))[0]
    assert plain.startswith("jogos de graça na Epic agora: Zi") and "lista completa" not in plain
    monkeypatch.setattr(config, "site_url", "https://braybotinho.com.br")
    linked = (await run(bot, "jogosgratis", platform="epic"))[0]
    assert linked.endswith(" | lista completa: https://braybotinho.com.br/gratis?loja=epic")
    assert (await run(bot, "jogosgratis"))[0].endswith("/gratis")


async def test_top_anime_links_with_the_period(bot, http, monkeypatch):
    from braybotinho import config

    monkeypatch.setattr(config, "site_url", "https://braybotinho.com.br")
    http.add("graphql.anilist.co", {"data": {"Page": {"media": [{"title": {"romaji": "Frieren"}, "averageScore": 91}]}}})
    assert (await run(bot, "topanime", period="geral"))[0].endswith("/lancamentos/animes?periodo=geral")
    assert (await run(bot, "topanime"))[0].endswith("/lancamentos/animes")


SHOP = {"data": {"date": "2026-12-10T00:00:00Z", "entries": [
    {"finalPrice": 1200, "regularPrice": 1500, "inDate": "2026-12-10T00:00:00Z", "outDate": "2026-12-14T23:59:59Z", "sortPriority": 5,
     "layout": {"name": "Master Chief"}, "brItems": [{"name": "Master Chief", "type": {"value": "outfit", "displayValue": "Traje"}}]},
    {"finalPrice": 800, "regularPrice": 800, "inDate": "2026-12-10T00:00:00Z", "outDate": "2026-12-14T23:59:59Z", "sortPriority": 1,
     "layout": {"name": "Master Chief"}, "brItems": [{"name": "Bateria Warthog", "type": {"value": "backpack", "displayValue": "Acessório"}}]},
    {"finalPrice": 500, "regularPrice": 500, "inDate": "2026-12-01T00:00:00Z", "outDate": "2026-12-20T23:59:59Z", "sortPriority": 0,
     "layout": {"name": "Músicas"}, "tracks": [{"title": "Hey Ya!", "artist": "Outkast"}]},
]}}


async def test_fortnite_shop_highlights_and_search(bot, http, monkeypatch):
    from braybotinho import config

    monkeypatch.setattr(config, "site_url", "https://braybotinho.com.br")
    http.add("fortnite-api.com/v2/shop", SHOP)
    today = (await run(bot, "lojafortnite"))[0]
    assert today.startswith("loja do Fortnite hoje (3 itens), novidades: Master Chief (1.200 V-Bucks, de 1.500) | Bateria Warthog (800 V-Bucks)")
    assert "Hey Ya" not in today and today.endswith("loja completa: https://braybotinho.com.br/fortnite")
    found = (await run(bot, "lojafortnite", name="hey ya"))[0]
    assert found.startswith("Hey Ya! (Outkast) (500 V-Bucks, até 20/12) está na loja, em Músicas")
    missing = (await run(bot, "lojafortnite", name="peely"))[0]
    assert missing.startswith("peely não está na loja do Fortnite hoje")


def test_fortnite_bundle_with_car_also_counts_as_car():
    from braybotinho.services.fortnite import simplify

    pacote = simplify({"bundle": {"name": "Pacote Mercedes"}, "cars": [{"name": "190E", "rarity": {"value": "rare"}}], "brItems": [{"name": "Skin"}]})
    assert (pacote["grupo"], pacote["grupos"]) == ("pacotes", ["carros"])
    so_skins = simplify({"bundle": {"name": "Pacote X"}, "brItems": [{"name": "Skin"}]})
    assert so_skins["grupos"] == []
    carro = simplify({"cars": [{"name": "Octane"}]})
    assert (carro["grupo"], carro["grupos"]) == ("carros", [])


def test_fortnite_ids_stay_the_same_between_days():
    from braybotinho.services.fortnite import simplify

    skin = simplify({"brItems": [{"id": "CID_123", "name": "Skin"}], "offerId": "v2:/hoje"})
    assert skin["id"] == "CID_123"
    a = simplify({"bundle": {"name": "P"}, "cars": [{"id": "Car_B"}, {"id": "Car_A"}], "offerId": "v2:/1"})
    b = simplify({"bundle": {"name": "P"}, "cars": [{"id": "Car_A"}, {"id": "Car_B"}], "offerId": "v2:/2"})
    assert a["id"] == b["id"] and a["id"].startswith("pacote:")
