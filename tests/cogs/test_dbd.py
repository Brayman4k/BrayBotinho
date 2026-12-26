# -*- coding: utf-8 -*-
"""%dbd e %setdbd (Steam e dbd.tricky.lol simulados)."""
import pytest

from braybotinho.services.dbd import millions, number, parse_profile
from tests.conftest import run

STEAM_ID = "76561198055429375"
PROFILE_XML = (f"<?xml version=\"1.0\"?><profile><steamID64>{STEAM_ID}</steamID64>"
               "<steamID><![CDATA[t.tv/Brayman4K]]></steamID><privacyState>public</privacyState></profile>")
STATS = {
    "steamid": int(STEAM_ID), "playtime": 192421, "general.bloodpoints": 440414262,
    "killer.survivors_sacrificed": 2909, "killer.survivors_killed": 160, "killer.perfect_games": 550,
    "survivor.escaped": 3744, "survivor.escaped_through_hatch": 400, "survivor.generators_repaired": 15096,
    "survivor.survivors_healed": 12285, "survivor.perfect_games": 952, "updated_at": 1795926904,
}


@pytest.fixture(autouse=True)
def no_snapshots():
    from braybotinho.ext.database import db

    db.execute("DELETE FROM dbd_snapshots")


@pytest.mark.parametrize("text, expected", [
    ("https://steamcommunity.com/id/Brayman4K/", ("vanity", "Brayman4K")),
    ("steamcommunity.com/profiles/76561198055429375/", ("id", STEAM_ID)),
    (STEAM_ID, ("id", STEAM_ID)),
    ("Brayman4K", ("vanity", "Brayman4K")),
    ("nome com espaço", None),
])
def test_parse_profile(text, expected):
    assert parse_profile(text) == expected


def test_numbers():
    assert number(15096) == "15.096" and millions(440414262) == "440 mi" and millions(1500000) == "1,5 mi" and millions(98000) == "98.000"


async def test_dbd_shows_the_stats(bot, http):
    http.add("steamcommunity.com/id/Brayman4K", PROFILE_XML)
    http.add("dbd.tricky.lol/api/playerstats", STATS)
    [reply] = await run(bot, "dbd", profile="https://steamcommunity.com/id/Brayman4K/")
    assert reply == ("t.tv/Brayman4K no DBD: 3.207 h jogadas, 440 mi de bloodpoints | "
                     "assassino: 2.909 sacrifícios, 160 mortes, 550 partidas perfeitas | "
                     "sobrevivente: 3.744 fugas (400 pelo alçapão), 15.096 geradores, 12.285 curas, 952 partidas perfeitas | "
                     "dados de 29/11")


async def test_dbd_private_and_unknown_profiles(bot, http):
    http.add("steamcommunity.com/id/privado", PROFILE_XML.replace("public</privacyState>", "private</privacyState>"))
    assert await run(bot, "dbd", profile="privado") == ["o perfil t.tv/Brayman4K na Steam é privado, então as estatísticas não aparecem"]
    http.add("steamcommunity.com/id/ninguem", "<response><error><![CDATA[The specified profile could not be found.]]></error></response>")
    assert (await run(bot, "dbd", profile="ninguem"))[0].startswith("não achei as estatísticas desse perfil")


async def test_setdbd_saves_the_streamer_profile(bot, http):
    from braybotinho.models.channel import ChannelModel

    channel = ChannelModel(id="8810", name="dbdcanal")
    channel.save()
    bot.channels["dbdcanal"] = channel
    try:
        http.add("steamcommunity.com/id/Brayman4K", PROFILE_XML)
        http.add("dbd.tricky.lol/api/playerstats", STATS)
        assert await run(bot, "setdbd", profile="Brayman4K", channel="dbdcanal") == ["só os moderadores do canal podem trocar o perfil"]
        assert await run(bot, "setdbd", profile="https://steamcommunity.com/id/Brayman4K/", channel="dbdcanal", mod=True) == [
            "perfil salvo: t.tv/Brayman4K! Agora qualquer um pode digitar %dbd"]
        assert ChannelModel.get("8810").dbd_steam_id == STEAM_ID
        http.add(f"steamcommunity.com/profiles/{STEAM_ID}", PROFILE_XML)
        [reply] = await run(bot, "dbd", profile="", channel="dbdcanal")
        assert reply.startswith("t.tv/Brayman4K no DBD:")
        assert await run(bot, "setdbd", profile="remover", channel="dbdcanal", mod=True) == ["o perfil do Dead by Daylight foi removido"]
        assert ChannelModel.get("8810").dbd_steam_id is None
    finally:
        bot.channels.pop("dbdcanal", None)


def test_killer_keeps_its_names(bot):
    assert bot.get_command("killer").name == bot.get_command("dbdkiller").name == "killer"
    assert bot.get_command("dbd").name == "dbd"


STEAM_RESPONSE = {"playerstats": {"steamID": STEAM_ID, "gameName": "", "stats": [
    {"name": "DBD_BloodwebPoints", "value": 440414262}, {"name": "DBD_SacrificedCampers", "value": 2909},
    {"name": "DBD_KilledCampers", "value": 160}, {"name": "DBD_SlasherMaxScoreByCategory", "value": 550},
    {"name": "DBD_Escape", "value": 3744}, {"name": "DBD_EscapeThroughHatch", "value": 400},
    {"name": "DBD_GeneratorPct_float", "value": 15096.038}, {"name": "DBD_HealPct_float", "value": 12285.15},
    {"name": "DBD_CamperMaxScoreByCategory", "value": 952}, {"name": "DBD_TrapPickup", "value": 81},
]}}
OWNED = {"response": {"games": [{"appid": 381210, "playtime_forever": 192421}]}}


@pytest.fixture
def steam(monkeypatch, http):
    from braybotinho import config

    monkeypatch.setattr(config, "steam_key", "chave-teste")
    http.add("steamcommunity.com/id/Brayman4K", PROFILE_XML)
    http.add(f"steamcommunity.com/profiles/{STEAM_ID}", PROFILE_XML)
    http.add("GetUserStatsForGame", STEAM_RESPONSE)
    http.add("GetOwnedGames", OWNED)
    return http


def steam_stats(**changes):
    stats = {"general.bloodpoints": 440414262, "killer.survivors_sacrificed": 2909, "killer.survivors_killed": 160,
             "killer.perfect_games": 550, "survivor.escaped": 3744, "survivor.escaped_through_hatch": 400,
             "survivor.generators_repaired": 15096, "survivor.survivors_healed": 12285, "survivor.perfect_games": 952,
             "playtime": 192421}
    return {**stats, **changes}


async def test_dbd_uses_steam_when_there_is_a_key(bot, steam):
    [reply] = await run(bot, "dbd", profile="Brayman4K")
    assert reply.endswith("952 partidas perfeitas")  # sem o "dados de", porque vem atualizado da Steam
    assert "key=chave-teste" in str(steam.calls[1].url) or steam.calls[1].params.get("key") == "chave-teste"
    from braybotinho.models import dbd_snapshot
    assert dbd_snapshot.latest(STEAM_ID)[1] == steam_stats()


async def test_dbd_falls_back_to_tricky_when_steam_fails(bot, steam):
    steam.add("GetUserStatsForGame", {}, status=503)
    steam.add("dbd.tricky.lol/api/playerstats", STATS)
    [reply] = await run(bot, "dbd", profile="Brayman4K")
    assert reply.endswith("dados de 29/11")


async def test_dbd_today_and_week(bot, steam):
    from datetime import datetime, timedelta

    from braybotinho.models import dbd_snapshot

    # uma foto de 10 dias atrás (antes da semana e do dia) e uma de 1 minuto atrás, antes de duas partidas
    dbd_snapshot.save(STEAM_ID, steam_stats(**{"survivor.escaped": 3700}), datetime.utcnow() - timedelta(days=10))
    [reply] = await run(bot, "dbd", profile="hoje Brayman4K")
    assert reply == ("t.tv/Brayman4K no DBD hoje | sobrevivente: 44 fugas, 0 geradores, 0 curas | +0 de bloodpoints")
    steam.add("GetUserStatsForGame", {"playerstats": {"stats": [
        {"name": "DBD_BloodwebPoints", "value": 440614262}, {"name": "DBD_SacrificedCampers", "value": 2913},
        {"name": "DBD_KilledCampers", "value": 161}, {"name": "DBD_SlasherMaxScoreByCategory", "value": 551},
        {"name": "DBD_Escape", "value": 3745}, {"name": "DBD_EscapeThroughHatch", "value": 400},
        {"name": "DBD_GeneratorPct_float", "value": 15098.5}, {"name": "DBD_HealPct_float", "value": 12286.4},
        {"name": "DBD_CamperMaxScoreByCategory", "value": 952}]}})
    steam.add("GetOwnedGames", {"response": {"games": [{"appid": 381210, "playtime_forever": 192421 + 90}]}})
    bot.get_command("dbd").component.dbd_api._profiles.clear()
    [reply] = await run(bot, "dbd", profile="Brayman4K semana")
    assert reply == ("t.tv/Brayman4K no DBD na semana (desde segunda) | assassino: 4 sacrifícios, 1 morte, 1 partida perfeita | "
                     "sobrevivente: 45 fugas, 2 geradores, 1 cura | +200.000 de bloodpoints, 1,5 h jogadas")


async def test_dbd_today_without_history_and_without_games(bot, steam):
    [reply] = await run(bot, "dbd", profile="Brayman4K hoje")
    assert reply == "t.tv/Brayman4K não jogou DBD hoje (contando desde " + reply.split("(contando desde ")[1]
    assert reply.endswith("quando o bot começou a acompanhar)")


async def test_snapshot_only_saved_when_numbers_change(bot):
    from datetime import datetime, timedelta

    from braybotinho.models import dbd_snapshot

    old = datetime.utcnow() - timedelta(days=40)
    assert dbd_snapshot.save("1", {"a": 1}, old)
    assert not dbd_snapshot.save("1", {"a": 1})
    assert dbd_snapshot.save("1", {"a": 2}, old + timedelta(days=1))
    assert dbd_snapshot.save("1", {"a": 3})  # apaga as antigas, menos a última antes do corte
    assert dbd_snapshot.baseline("1", datetime.utcnow() - timedelta(days=1))[1] == {"a": 2}


async def test_routine_saves_the_channels_profiles(bot, steam):
    from braybotinho.models import dbd_snapshot
    from braybotinho.models.channel import ChannelModel

    channel = ChannelModel(id="8811", name="rotinadbd", dbd_steam_id=STEAM_ID)
    bot.channels["rotinadbd"] = channel
    try:
        await bot.get_command("dbd").component.snapshot_dbd_profiles()
        assert dbd_snapshot.latest(STEAM_ID)[1] == steam_stats()
    finally:
        bot.channels.pop("rotinadbd", None)


SHRINE = {"id": 623, "start": 1797346800, "end": 1797951599, "perks": [
    {"id": "Coulrophobia", "bloodpoints": 100000, "shards": 2000},
    {"id": "K42P02", "bloodpoints": 100000, "shards": 2000},
    {"id": "S30P02", "bloodpoints": 100000, "shards": 2000},
    {"id": "Desconhecida", "bloodpoints": 100000, "shards": 2000},
]}
PERKS = {
    "Coulrophobia": {"name": "Coulrophobia", "role": "killer", "character": 268435467},
    "K42P02": {"name": "Secret Project", "role": "killer", "character": 268435497},
    "S30P02": {"name": "Empathic Connection", "role": "survivor", "character": 29},
}
CHARACTERS = {"268435467": {"name": "The Clown"}, "268435497": {"name": "The First"}, "29": {"name": "Yoichi Asakawa"}}


async def test_santuario_shows_the_weekly_perks(bot, http, monkeypatch):
    monkeypatch.setattr("braybotinho.services.dbd.time.time", lambda: SHRINE["start"] + 3600)
    bot.get_command("santuario").component.dbd_api._cache.clear()
    http.add("dbd.tricky.lol/api/shrine", SHRINE)
    http.add("dbd.tricky.lol/api/perks", PERKS)
    http.add("dbd.tricky.lol/api/characters", CHARACTERS)
    replies = await run(bot, "santuario")
    assert replies == [
        "santuário de segredos (troca ter 22/12 às 12h): Coulrofobia (The Clown) | Secret Project (The First) | "
        "Ligação Empática (Yoichi Asakawa) | Desconhecida, 2.000 fragmentos cada 🛐"
    ]
    calls = len(http.calls)
    await run(bot, "santuario")  # guardado até a troca
    assert len(http.calls) == calls


async def test_santuario_when_the_site_fails(bot, http):
    bot.get_command("santuario").component.dbd_api._cache.clear()
    http.add("dbd.tricky.lol/api/shrine", {}, status=503)
    assert await run(bot, "santuario") == ["não consegui ver o santuário agora, tente daqui a pouco"]


def test_perks_in_portuguese():
    from braybotinho.services.dbd import perks_pt

    names = perks_pt()
    assert names["S33P02"] == "Reconforto" and names["BBQAndChilli"] == "Churrasco com Chili"
    assert len(names) > 250 and "K42P02" not in names  # perk nova, ainda sem nome na wiki: fica em inglês
