# -*- coding: utf-8 -*-
"""%valorant e %setvalorant (API da HenrikDev simulada)."""
import pytest

from braybotinho import config
from braybotinho.services.henrikdev import parse_riot_id, tier_pt
from tests.conftest import run

MMR = {"status": 200, "data": {
    "account": {"name": "tisora", "tag": "zzz"},
    "peak": {"tier": {"id": 27, "name": "Radiant"}},
    "current": {"tier": {"id": 22, "name": "Immortal 2"}, "rr": 60, "last_change": -18, "leaderboard_placement": None},
}}
MATCHES = {"status": 200, "data": [{
    "meta": {"map": {"name": "Ascent"}}, "teams": {"red": 13, "blue": 9},
    "stats": {"team": "Red", "character": {"name": "Jett"}, "kills": 20, "deaths": 12, "assists": 4,
              "shots": {"head": 10, "body": 28, "leg": 2}},
}]}
NO_HISTORY = {"status": 200, "data": []}


@pytest.fixture
def ligado(monkeypatch):
    monkeypatch.setattr(config, "henrik_key", "HDEV-teste")


@pytest.mark.parametrize("text, expected", [
    ("tisora#zzz", ("tisora", "zzz")),
    ("MIBR kringv1 # jska", ("MIBR kringv1", "jska")),
    ("@nome#BR1", ("nome", "BR1")),
    ("CRT SraShigure愛#CRT", ("CRT SraShigure愛", "CRT")),
    ("CRT SraShigure愛#CRT \U000E0000", ("CRT SraShigure愛", "CRT")),  # o caractere invisível do Chatterino/7TV
    ("tisora#zzz\u200b", ("tisora", "zzz")),
    ("https://tracker.gg/valorant/profile/riot/CRT%20SraShigure%E6%84%9B%23CRT/overview", ("CRT SraShigure愛", "CRT")),
    ("tracker.gg/valorant/profile/riot/tisora%23zzz/overview?platform=pc", ("tisora", "zzz")),
    ("https://tracker.gg/valorant/profile/riot/tisora%23zzz", ("tisora", "zzz")),
    ("semtag", None),
    ("a#b", None),
])
def test_parse_riot_id(text, expected):
    assert parse_riot_id(text) == expected


def test_tier_names_in_portuguese():
    assert tier_pt("Immortal 3") == "Imortal 3" and tier_pt("Radiant") == "Radiante" and tier_pt("") == "sem rank"


async def test_valorant_shows_rank_and_last_match(bot, http, ligado):
    http.add("v3/mmr/br/pc/tisora/zzz", MMR)
    http.add("v1/stored-matches/br/tisora/zzz", MATCHES)
    http.add("v2/stored-mmr-history/br/pc/tisora/zzz", NO_HISTORY)
    [reply] = await run(bot, "valorant", riot_id="tisora#zzz")
    assert reply == ("tisora#zzz está Imortal 2 com 60 RR (-18 na última) | maior rank: Radiante | "
                     "última competitiva: vitória 13-9 de Jett em Ascent (20/12/4) | "
                     "tracker.gg/valorant/profile/riot/tisora%23zzz/overview")
    assert http.calls[0].headers["Authorization"] == "HDEV-teste"


async def test_valorant_falls_back_to_the_account_region(bot, http, ligado):
    http.add("v3/mmr/br/pc/euro/eu1", {"errors": [{"code": 22}]}, status=404)
    http.add("v2/account/euro/eu1", {"status": 200, "data": {"region": "eu"}})
    http.add("v3/mmr/eu/pc/euro/eu1", {"status": 200, "data": {"account": {"name": "euro", "tag": "eu1"},
                                                                "current": {"tier": {"name": "Gold 1"}, "rr": 5}}})
    http.add("v1/stored-matches/eu/euro/eu1", {"status": 200, "data": []})
    [reply] = await run(bot, "valorant", riot_id="euro#eu1")
    assert reply.startswith("euro#eu1 está Ouro 1 com 5 RR | tracker.gg")


async def test_valorant_unknown_account_and_bad_input(bot, http, ligado):
    http.add("v3/mmr/br/pc/ninguem/000", {"errors": [{"code": 22}]}, status=404)
    http.add("v2/account/ninguem/000", {"errors": [{"code": 22}]}, status=404)
    assert await run(bot, "valorant", riot_id="ninguem#000") == ["não achei ninguem#000 no Valorant (confira o nome e a tag)"]
    assert await run(bot, "valorant", riot_id="semtag") == ["use o Riot ID com a tag, ex: %valorant nome#tag (e depois semana, kda ou hs, se quiser)"]
    assert (await run(bot, "valorant", riot_id=""))[0].startswith("para usar: %valorant nome#tag")


async def test_valorant_off_without_key(bot):
    assert await run(bot, "valorant", riot_id="tisora#zzz") == ["o %valorant ainda não está ligado neste bot"]


async def test_setvalorant_saves_the_streamer_id(bot, http, ligado):
    from braybotinho.models.channel import ChannelModel

    channel = ChannelModel(id="8801", name="valocanal")
    channel.save()
    bot.channels["valocanal"] = channel
    try:
        assert await run(bot, "setvalorant", riot_id="tisora#zzz", channel="valocanal") == ["só os moderadores do canal podem trocar o Riot ID"]
        [reply] = await run(bot, "setvalorant", riot_id="tisora # zzz", channel="valocanal", mod=True)
        assert reply.startswith("Riot ID salvo: tisora#zzz!")
        assert ChannelModel.get("8801").valorant_id == "tisora#zzz"
        http.add("v3/mmr/br/pc/tisora/zzz", MMR)
        http.add("v1/stored-matches/br/tisora/zzz", MATCHES)
        http.add("v2/stored-mmr-history/br/pc/tisora/zzz", NO_HISTORY)
        [reply] = await run(bot, "valorant", riot_id="", channel="valocanal")
        assert reply.startswith("tisora#zzz está Imortal 2")
        assert await run(bot, "setvalorant", riot_id="remover", channel="valocanal", mod=True) == ["o Riot ID do canal foi removido"]
        assert ChannelModel.get("8801").valorant_id is None
    finally:
        bot.channels.pop("valocanal", None)


async def test_wins_and_losses_of_the_day(bot, http, ligado, monkeypatch):
    """Só contam as competitivas desde a meia-noite de Brasília; o RR do dia é a soma do histórico."""
    from datetime import datetime, timezone

    match = lambda when, red, blue, team: {"meta": {"id": when, "started_at": when, "map": {"name": "Bind"}}, "teams": {"red": red, "blue": blue},
                                           "stats": {"team": team, "character": {"name": "Omen"}, "kills": 1, "deaths": 2, "assists": 3}}
    http.add("v3/mmr/br/pc/dia/123", MMR)
    http.add("v1/stored-matches/br/dia/123", {"status": 200, "data": [
        match("2026-12-16T22:00:00Z", 13, 5, "Red"),    # 19h de Brasília: vitória
        match("2026-12-16T20:00:00Z", 13, 11, "Blue"),  # derrota
        match("2026-12-16T04:00:00Z", 13, 2, "Red"),    # 1h da manhã de hoje: vitória
        match("2026-12-16T02:00:00Z", 13, 2, "Red"),    # 23h de ontem: não conta
    ]})
    http.add("v2/mmr-history/br/pc/dia/123", {"status": 200, "data": {"history": [
        {"match_id": "2026-12-16T22:00:00Z", "last_change": 21}, {"match_id": "2026-12-16T20:00:00Z", "last_change": -17},
        {"match_id": "2026-12-16T04:00:00Z", "last_change": 19}, {"match_id": "2026-12-16T02:00:00Z", "last_change": 30},
    ]}})
    extras = bot.get_command("valorant")._callback.__globals__
    real_day_start = extras["HenrikDev"].profile.__globals__["day_start"]
    monkeypatch.setitem(extras["HenrikDev"].profile.__globals__, "day_start",
                        lambda tz, now=None: real_day_start(tz, datetime(2026, 12, 16, 23, 0, tzinfo=timezone.utc)))
    [reply] = await run(bot, "valorant", riot_id="dia#123")
    assert "| hoje: 2 vitórias e 1 derrota, +23 RR |" in reply



async def test_week_and_performance_views(bot, http, ligado, monkeypatch):
    from datetime import datetime, timezone

    def match(when, red, blue, team, k, d, a, head, body):
        return {"meta": {"id": when, "started_at": when, "map": {"name": "Bind"}}, "teams": {"red": red, "blue": blue},
                "stats": {"team": team, "character": {"name": "Omen"}, "kills": k, "deaths": d, "assists": a,
                          "shots": {"head": head, "body": body, "leg": 0}}}
    http.add("v3/mmr/br/pc/semana/123", MMR)
    http.add("v1/stored-matches/br/semana/123", {"status": 200, "data": [
        match("2026-12-16T22:00:00Z", 13, 5, "Red", 20, 10, 5, 10, 30),   # quarta: vitória
        match("2026-12-14T20:00:00Z", 13, 11, "Blue", 10, 15, 5, 5, 35),  # segunda: derrota
        match("2026-12-13T20:00:00Z", 13, 2, "Red", 30, 5, 10, 15, 25),   # domingo: semana passada
    ]})
    # o histórico ao vivo só tem a partida de quarta; a de segunda vem do histórico guardado
    http.add("v2/mmr-history/br/pc/semana/123", {"status": 200, "data": {"history": [
        {"match_id": "2026-12-16T22:00:00Z", "last_change": 21},
    ]}})
    http.add("v2/stored-mmr-history/br/pc/semana/123", {"status": 200, "data": [
        {"match_id": "2026-12-16T22:00:00Z", "last_change": 21}, {"match_id": "2026-12-14T20:00:00Z", "last_change": -17},
        {"match_id": "2026-12-13T20:00:00Z", "last_change": 30},
    ]})
    service = bot.get_command("valorant")._callback.__globals__["HenrikDev"].profile.__globals__
    real_day_start = service["day_start"]
    monkeypatch.setitem(service, "day_start", lambda tz, now=None: real_day_start(tz, datetime(2026, 12, 16, 23, 0, tzinfo=timezone.utc)))

    [reply] = await run(bot, "valorant", riot_id="semana#123 semana")
    assert reply.startswith("tisora#zzz na semana (desde segunda): 1 vitória e 1 derrota, +4 RR | está Imortal 2 com 60 RR |")

    [reply] = await run(bot, "valorant", riot_id="kda semana#123")  # a palavra pode vir antes do Riot ID
    # 60 abates, 30 mortes, 20 assistências em 3 partidas; 30 tiros na cabeça de 120
    assert reply.startswith("tisora#zzz nas últimas 3 competitivas: K/D 2,00, KDA 2,67 (20/10/7 por partida), HS 25%, 67% de vitórias |")
    assert sum("semana/123" in call.url for call in http.calls) == 4  # o kda veio do que já estava guardado


async def test_smurf_has_its_own_saved_id(bot, http, ligado):
    from braybotinho.models.channel import ChannelModel

    channel = ChannelModel(id="8802", name="smurfcanal", valorant_id="principal#br1")
    channel.save()
    bot.channels["smurfcanal"] = channel
    try:
        assert (await run(bot, "valorantsmurf", riot_id="", channel="smurfcanal"))[0].startswith("para usar: %valorantsmurf nome#tag")
        assert await run(bot, "setvalorantsmurf", riot_id="tisora#zzz", channel="smurfcanal") == ["só os moderadores do canal podem trocar o Riot ID"]
        [reply] = await run(bot, "setvalorantsmurf", riot_id="tisora#zzz", channel="smurfcanal", mod=True)
        assert reply == "Riot ID salvo: tisora#zzz! Agora qualquer um pode digitar %valorantsmurf para ver o rank"
        saved = ChannelModel.get("8802")
        assert saved.valorant_smurf_id == "tisora#zzz" and saved.valorant_id == "principal#br1"  # a principal continua
        assert await run(bot, "setvalorantsmurf", riot_id="", channel="smurfcanal") == ["o Riot ID da smurf é tisora#zzz (veja com %valorantsmurf)"]
        http.add("v3/mmr/br/pc/tisora/zzz", MMR)
        http.add("v1/stored-matches/br/tisora/zzz", MATCHES)
        http.add("v2/stored-mmr-history/br/pc/tisora/zzz", NO_HISTORY)
        [reply] = await run(bot, "valorantsmurf", riot_id="kda", channel="smurfcanal")
        assert reply.startswith("tisora#zzz na última competitiva: K/D 1,67, KDA 2,00 (20/12/4 por partida), HS 25%")
        assert await run(bot, "setvalorantsmurf", riot_id="remover", channel="smurfcanal", mod=True) == ["o Riot ID da smurf foi removido"]
        assert ChannelModel.get("8802").valorant_smurf_id is None and ChannelModel.get("8802").valorant_id == "principal#br1"
    finally:
        bot.channels.pop("smurfcanal", None)



def test_smurf_aliases(bot):
    for alias in ("valorantsmurf", "valsmurf", "valosmurf"):
        assert bot.get_command(alias).name == "valorantsmurf"
    for alias in ("setvalorantsmurf", "setvalsmurf", "setvalosmurf"):
        assert bot.get_command(alias).name == "setvalorantsmurf"



async def test_setvalorant_accepts_a_tracker_link(bot, ligado):
    from braybotinho.models.channel import ChannelModel

    channel = ChannelModel(id="8803", name="linkcanal")
    channel.save()
    bot.channels["linkcanal"] = channel
    try:
        link = "https://tracker.gg/valorant/profile/riot/CRT%20SraShigure%E6%84%9B%23CRT/overview"
        [reply] = await run(bot, "setvalorant", riot_id=link, channel="linkcanal", mod=True)
        assert reply.startswith("Riot ID salvo: CRT SraShigure愛#CRT!")
        [reply] = await run(bot, "setsmurf", riot_id="tracker.gg/valorant/profile/riot/tisora%23zzz/overview", channel="linkcanal", mod=True)
        assert reply.startswith("Riot ID salvo: tisora#zzz!")
        saved = ChannelModel.get("8803")
        assert (saved.valorant_id, saved.valorant_smurf_id) == ("CRT SraShigure愛#CRT", "tisora#zzz")
    finally:
        bot.channels.pop("linkcanal", None)



async def test_week_rr_left_out_when_a_match_is_missing(bot, http, ligado, monkeypatch):
    """Sem o RR de todas as partidas, mostra só vitórias e derrotas (antes saía +0 RR)."""
    from datetime import datetime, timezone

    played = lambda mid, when: {"meta": {"id": mid, "started_at": when, "map": {"name": "Bind"}}, "teams": {"red": 13, "blue": 5},
                                "stats": {"team": "Red", "character": {"name": "Omen"}, "kills": 1, "deaths": 1, "assists": 1}}
    http.add("v3/mmr/br/pc/falta/123", MMR)
    http.add("v1/stored-matches/br/falta/123", {"status": 200, "data": [played("a", "2026-12-16T22:00:00Z"), played("b", "2026-12-15T22:00:00Z")]})
    http.add("v2/mmr-history/br/pc/falta/123", {"status": 200, "data": {"history": [{"match_id": "a", "last_change": 20}]}})
    http.add("v2/stored-mmr-history/br/pc/falta/123", {"status": 200, "data": []})
    service = bot.get_command("valorant")._callback.__globals__["HenrikDev"].profile.__globals__
    real_day_start = service["day_start"]
    monkeypatch.setitem(service, "day_start", lambda tz, now=None: real_day_start(tz, datetime(2026, 12, 16, 23, 0, tzinfo=timezone.utc)))
    [reply] = await run(bot, "valorant", riot_id="falta#123 semana")
    assert reply.startswith("tisora#zzz na semana (desde segunda): 2 vitórias e 0 derrotas | está")
