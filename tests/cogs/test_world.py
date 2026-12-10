# -*- coding: utf-8 -*-
from tests.conftest import run

MEGA = {
    "numero": 3096, "dataApuracao": "08/12/2026", "listaDezenas": ["28", "30", "36", "44", "53", "59"],
    "listaDezenasSegundoSorteio": None, "trevosSorteados": None, "nomeTimeCoracaoMesSorte": "\x00\x00",
    "listaRateioPremio": [{"numeroDeGanhadores": 0, "valorPremio": 0.0}], "acumulado": True,
    "dataProximoConcurso": "10/12/2026", "valorEstimadoProximoConcurso": 7000000.0,
}


async def test_loteria_default_is_megasena(bot, http):
    http.add("portaldeloterias/api/megasena", MEGA)
    reply = (await run(bot, "loteria"))[0]
    assert reply == "🍀 Mega-Sena 3096 (08/12): 28 30 36 44 53 59 | acumulou! 💸 | próximo sorteio 10/12, estimativa de R$ 7 milhões"


async def test_loteria_by_alias_with_winner_and_extras(bot, http):
    http.add("portaldeloterias/api/timemania", {
        **MEGA, "numero": 2478, "listaDezenas": ["05", "23"], "nomeTimeCoracaoMesSorte": "MANAUS           /AM",
        "acumulado": False, "listaRateioPremio": [{"numeroDeGanhadores": 1, "valorPremio": 6300000.0}],
    })
    reply = (await run(bot, "loteria", game="timemania"))[0]
    assert "Timemania 2478" in reply and "time do coração: Manaus/AM" in reply and "1 ganhador de R$ 6,3 milhões" in reply


async def test_loteria_unknown_game(bot):
    assert (await run(bot, "loteria", game="bingo"))[0].startswith("para usar:")


async def test_pais(bot, http):
    http.add("localidades/paises", [{"id": {"ISO-ALPHA-2": "JP"}, "nome": "Japão"}, {"id": {"ISO-ALPHA-2": "US"}, "nome": "Estados Unidos da América"}])
    http.add("/paises/US/indicadores", [])
    http.add("/paises/US", [{
        "nome": {"abreviado": "Estados Unidos da América"}, "area": {"total": "9833517"},
        "localizacao": {"regiao": {"nome": "América"}, "sub-regiao": {"nome": "América do Norte"}},
        "linguas": [{"nome": "inglês"}], "governo": {"capital": {"nome": "Washington"}},
        "unidades-monetarias": [{"nome": "Dólar dos Estados Unidos"}],
    }])
    reply = (await run(bot, "pais", name="eua"))[0]
    assert reply.startswith("🇺🇸 Estados Unidos da América: capital Washington, América do Norte")
    assert "9.833.517 km²" in reply
    assert await run(bot, "pais", name="nárnia") == ["não achei esse país"]


async def test_hora(bot, http):
    http.add("geocoding-api.open-meteo.com", {"results": [
        {"name": "Tóquio", "country": "Japão", "country_code": "JP", "timezone": "Asia/Tokyo", "population": 9000000, "latitude": 0, "longitude": 0},
    ]})
    reply = (await run(bot, "hora", city="tokyo"))[0]
    assert reply.startswith("🕐 em Tóquio (Japão) agora são") and "12h a mais que Brasília" in reply


async def test_meme_with_slash_and_pipe(bot, http):
    http.add("api.memegen.link/templates", [{"id": "drake", "lines": 2}, {"id": "db", "lines": 3}])
    assert await run(bot, "meme", "drake", text="estudar / jogar") == ["🖼️ https://api.memegen.link/images/drake/estudar/jogar.png"]
    assert await run(bot, "meme", "namorado", text="eu | bot | código") == ["🖼️ https://api.memegen.link/images/db/eu/bot/c%C3%B3digo.png"]
    assert "MEMES.md" in (await run(bot, "meme", "xyz", text="oi"))[0]


def test_meme_escape():
    from braybotinho.services.memegen import Memegen

    assert Memegen.url("stonks", ["100% certo?", "a_b-c"]) == "https://api.memegen.link/images/stonks/100~p_certo~q/a__b--c.png"


def test_money_format():
    from braybotinho.cogs.world import money, people

    assert money(7_000_000) == "R$ 7 milhões"
    assert money(1_000_000) == "R$ 1 milhão"
    assert money(450_000) == "R$ 450 mil"
    assert money(804.73) == "R$ 804,73"
    assert people(1_410_000_000) == "1,41 bilhões"


async def test_hora_uses_the_saved_city(bot, http):
    from braybotinho.models.user import UserModel

    http.add("geocoding-api.open-meteo.com", {"results": [
        {"name": "Lisboa", "country": "Portugal", "country_code": "PT", "timezone": "Europe/Lisbon", "population": 500000, "latitude": 0, "longitude": 0},
    ]})
    UserModel.get_or_create("h1", name="portuga").update_settings(city="Lisboa")
    reply = (await run(bot, "hora", author="portuga", author_id="h1", user=True))[0]
    assert reply.startswith("🕐 em Lisboa (Portugal) agora são") and "a mais que Brasília" in reply
    assert (await run(bot, "hora", author="semcidade", author_id="h2", user=True))[0].startswith("🕐 em Brasília agora são")
