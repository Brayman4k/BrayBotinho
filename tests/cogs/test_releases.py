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


OFFER = {"titulo": "SSD 1TB", "preco": "1.299,90", "post_url": "https://t.me/c/1/2", "canal_url": "https://t.me/canal"}


async def test_promo_only_in_owner_channel(bot, http, monkeypatch):
    from braybotinho import config
    from braybotinho.services.promo import Promo

    http.add("promo.test/oferta-atual", OFFER)
    monkeypatch.setattr(bot.get_command("promo").component, "promo_api", Promo("http://promo.test"))
    assert await run(bot, "promo", channel="outro") == []
    assert await run(bot, "promo", channel=config.dev) == [
        "🔥 SSD 1TB por R$ 1.299,90: https://t.me/c/1/2 | mais ofertas: https://t.me/canal"]
    http.add("promo.test/oferta-atual", {**OFFER, "preco": None})
    assert (await run(bot, "promo", channel=config.dev))[0] == "🔥 SSD 1TB: https://t.me/c/1/2 | mais ofertas: https://t.me/canal"


async def test_promo_without_offer_or_url(bot, http, monkeypatch):
    from braybotinho import config
    from braybotinho.services.promo import Promo

    cog = bot.get_command("promo").component
    http.add("promo.test/oferta-atual", "", status=204)
    monkeypatch.setattr(cog, "promo_api", Promo("http://promo.test"))
    monkeypatch.setattr(config, "promo_channel_url", "https://t.me/canal")
    assert await run(bot, "promo", channel=config.dev) == ["ofertas de tecnologia e games com link de afiliado: https://t.me/canal"]
    monkeypatch.setattr(cog, "promo_api", None)  # PROMO_URL vazio: só o convite
    assert await run(bot, "promo", channel=config.dev) == ["ofertas de tecnologia e games com link de afiliado: https://t.me/canal"]
    monkeypatch.setattr(config, "promo_channel_url", "")
    assert await run(bot, "promo", channel=config.dev) == []


async def test_promo_usa_o_link_curto_quando_vem(bot, http, monkeypatch):
    from braybotinho import config
    from braybotinho.services.promo import Promo

    monkeypatch.setattr(bot.get_command("promo").component, "promo_api", Promo("http://promo.test"))
    http.add("promo.test/oferta-atual", {**OFFER, "link": "https://ofertas.braybotinho.com.br/o/x7k2pw"})
    assert await run(bot, "promo", channel=config.dev) == [
        "🔥 SSD 1TB por R$ 1.299,90: https://ofertas.braybotinho.com.br/o/x7k2pw | mais ofertas: https://t.me/canal"]
    http.add("promo.test/oferta-atual", {**OFFER, "link": None})
    assert (await run(bot, "promo", channel=config.dev))[0].endswith("https://t.me/c/1/2 | mais ofertas: https://t.me/canal")
