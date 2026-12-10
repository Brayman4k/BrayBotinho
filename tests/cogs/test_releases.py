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
    assert linked.endswith(" | lista completa: https://braybotinho.com.br/lancamentos/gratis?loja=epic")
    assert (await run(bot, "jogosgratis"))[0].endswith("/lancamentos/gratis")


async def test_top_anime_links_with_the_period(bot, http, monkeypatch):
    from braybotinho import config

    monkeypatch.setattr(config, "site_url", "https://braybotinho.com.br")
    http.add("graphql.anilist.co", {"data": {"Page": {"media": [{"title": {"romaji": "Frieren"}, "averageScore": 91}]}}})
    assert (await run(bot, "topanime", period="geral"))[0].endswith("/lancamentos/animes?periodo=geral")
    assert (await run(bot, "topanime"))[0].endswith("/lancamentos/animes")
