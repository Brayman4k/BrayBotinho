# -*- coding: utf-8 -*-
import pytest

from tests.conftest import run


def row(position, name, short, tla, team_id, points, won=10, draw=5, lost=5, goal_difference=0):
    return {"position": position, "team": {"name": name, "shortName": short, "tla": tla, "id": team_id},
            "points": points, "playedGames": 38, "won": won, "draw": draw, "lost": lost, "goalDifference": goal_difference}


TABLE = [
    row(1, "CR Flamengo", "Flamengo", "FLA", 1, 82, 24, 10, 4, 43),
    row(2, "SE Palmeiras", "Palmeiras", "PAL", 2, 75),
    row(3, "Cruzeiro EC", "Cruzeiro", "CRU", 3, 72),
    row(4, "Fluminense FC", "Fluminense", "FLU", 4, 63),
    row(5, "EC Bahia", "Bahia", "BAH", 5, 60),
    row(6, "CA Mineiro", "Mineiro", "CAM", 6, 52),
    row(7, "Botafogo FR", "Botafogo", "BOT", 7, 43),
    row(8, "SC Internacional", "Internacional", "SCI", 8, 41),
    row(9, "Clube do Remo", "Clube do Remo", "CRE", 9, 32),
    row(10, "Chapecoense AF", "Chapecoense", "CHA", 10, 25),
]
SEASON = {"startDate": "2026-01-28", "endDate": "2026-12-02", "currentMatchday": 38, "winner": None}


@pytest.fixture
def football(http, monkeypatch):
    from braybotinho.ext.config import config

    monkeypatch.setattr(config, "football_data_key", "chave-teste")
    http.add("competitions/BSA/standings", {"season": SEASON, "standings": [{"type": "TOTAL", "table": TABLE}]})
    return http


async def test_brasileirao_top_and_z4(bot, football):
    top = (await run(bot, "brasileirao"))[0]
    assert top.startswith("Brasileirão 2026 🏆 Flamengo campeão! 1º Flamengo 82 pts")
    z4 = (await run(bot, "brasileirao", option="z4"))[0]
    assert "rebaixados" in z4 and "10º Chapecoense 25 pts" in z4 and "7º Botafogo" in z4


async def test_time_with_nickname(bot, football):
    football.add("/matches", {"matches": []})  # outros times: sem jogos
    football.add("teams/1/matches", {"matches": [
        {"utcDate": "2026-12-03T00:00:00Z", "status": "FINISHED", "homeTeam": {"id": 1, "name": "CR Flamengo", "shortName": "Flamengo"},
         "awayTeam": {"id": 10, "name": "Chapecoense AF", "shortName": "Chapecoense"}, "score": {"winner": "HOME_TEAM"}},
        {"utcDate": "2026-11-29T00:00:00Z", "status": "FINISHED", "homeTeam": {"id": 3, "name": "Cruzeiro EC", "shortName": "Cruzeiro"},
         "awayTeam": {"id": 1, "name": "CR Flamengo", "shortName": "Flamengo"}, "score": {"winner": "DRAW"}},
    ]})
    reply = (await run(bot, "time", name="mengão"))[0]
    assert reply.startswith("Flamengo: 1º lugar, 82 pts em 38 jogos (24V 10E 4D, saldo +43)")
    assert "últimos: ➖✅" in reply  # em ordem de data
    assert (await run(bot, "time", name="galo"))[0].startswith("Atlético-MG:")
    assert await run(bot, "time", name="barcelona") == ["não achei esse time na Série A do Brasileirão"]


async def test_time_without_key(bot, monkeypatch):
    from braybotinho.ext.config import config

    monkeypatch.setattr(config, "football_data_key", "")
    assert "FOOTBALL_DATA_KEY" in (await run(bot, "time", name="flamengo"))[0]


async def test_libertadores_champion(bot, http, monkeypatch):
    from braybotinho.ext.config import config

    monkeypatch.setattr(config, "football_data_key", "chave-teste")
    http.add("competitions/CLI/matches", {"matches": [
        {"utcDate": "2026-11-28T20:00:00Z", "status": "FINISHED", "stage": "FINAL",
         "homeTeam": {"id": 2, "name": "SE Palmeiras", "shortName": "Palmeiras"},
         "awayTeam": {"id": 50, "name": "Estudiantes de La Plata", "shortName": "Estudiantes LP"},
         "score": {"winner": "HOME_TEAM", "fullTime": {"home": 1, "away": 0}, "penalties": None}},
    ]})
    assert await run(bot, "libertadores") == ["🏆 Libertadores 2026: Palmeiras campeão! Final: Palmeiras 1x0 Estudiantes LP (28/11) ⚽"]


def test_score_discounts_penalties():
    from braybotinho.cogs.futebol import Futebol as Extras

    match = {"homeTeam": {"name": "A", "shortName": "A"}, "awayTeam": {"name": "B", "shortName": "B"},
             "score": {"fullTime": {"home": 5, "away": 4}, "penalties": {"home": 4, "away": 3}}}
    assert Extras.score(match) == "A 1x1 B (4x3 nos pênaltis)"


async def test_significado(bot, http):
    xml = ('<entry id="saudade"><form><orth>Saudade</orth></form><sense><gramGrp>f.</gramGrp>'
           '<def>\nLembrança triste.\n_Pesar_ pela ausência.\nNostalgia^2.\n</def></sense></entry>')
    http.add("api.dicionario-aberto.net/word/saudade", [{"xml": xml}])
    http.add("api.dicionario-aberto.net/word/xablau", [])
    assert await run(bot, "significado", word="saudade") == ["📚 Saudade (f.): 1. Lembrança triste. | 2. Pesar pela ausência. | 3. Nostalgia."]
    assert await run(bot, "significado", word="xablau") == ["não achei essa palavra no dicionário"]


async def test_ddd(bot, http):
    http.add("brasilapi.com.br/api/ddd/v1/21", {"state": "RJ", "cities": ["NITERÓI", "RIO DE JANEIRO", "SÃO JOÃO DE MERITI"]})
    http.add("brasilapi.com.br/api/ddd/v1/20", {"message": "não existe"}, status=404)
    assert await run(bot, "ddd", "21") == ["☎️ DDD 21: Rio de Janeiro, 3 cidades (Rio de Janeiro, Niterói, São João de Meriti)"]
    assert await run(bot, "ddd", "20") == ["o DDD 20 não existe"]
    assert (await run(bot, "ddd", "abc"))[0].startswith("para usar:")


async def test_steam(bot, http):
    http.add("storesearch", {"items": [{"type": "app", "name": "Hollow Knight", "id": 367520}]})
    http.add("appdetails", {"367520": {"success": True, "data": {"price_overview": {
        "final_formatted": "R$ 23,49", "initial_formatted": "R$ 46,99", "discount_percent": 50}}}})
    assert await run(bot, "steam", game="hollow knight") == [
        "🎮 Hollow Knight: R$ 23,49 🔥 -50% (era R$ 46,99) https://store.steampowered.com/app/367520"
    ]


async def test_steam_free_game(bot, http):
    http.add("storesearch", {"items": [{"type": "app", "name": "Counter-Strike 2", "id": 730}]})
    http.add("appdetails?appids=730", {"730": {"success": True, "data": []}})
    http.add("filters=price_overview", {"730": {"success": True, "data": []}})
    http.add("api/appdetails", {"730": {"success": True, "data": {"is_free": True}}})
    assert "é de graça 🆓" in (await run(bot, "steam", game="counter strike 2"))[0]


async def test_mc(bot, http):
    http.add("api.mcstatus.io/v2/status/java/mc.exemplo.net", {
        "online": True, "players": {"online": 10, "max": 100}, "version": {"name_clean": "1.21"}, "motd": {"clean": "Bem-vindo"}})
    http.add("api.mcstatus.io/v2/status/java/offline.net", {"online": False})
    assert await run(bot, "mc", "mc.exemplo.net") == ["⛏️ mc.exemplo.net está online: 10/100 jogadores | versão 1.21 | Bem-vindo"]
    assert await run(bot, "mc", "offline.net") == ["⛏️ offline.net está offline (ou não existe)"]
    assert (await run(bot, "mc", "http://x"))[0].startswith("para usar:")


def test_moon_phases():
    from datetime import datetime

    from braybotinho.utils.moon import moon

    assert moon(datetime.fromisoformat("2026-12-09T12:00:00+00:00"))["phase"] == "lua nova"
    full = moon(datetime.fromisoformat("2026-12-24T12:00:00+00:00"))
    assert full["phase"] == "lua cheia" and full["illumination"] >= 98


def test_find_team_by_nickname():
    from braybotinho.services.footballdata import find_team, team_name

    assert find_team(TABLE, "mengão")["team"]["shortName"] == "Flamengo"
    assert find_team(TABLE, "FLU")["team"]["shortName"] == "Fluminense"
    assert team_name(find_team(TABLE, "galo")["team"]) == "Atlético-MG"
    assert team_name(find_team(TABLE, "remo")["team"]) == "Remo"
    assert find_team(TABLE, "real madrid") is None
