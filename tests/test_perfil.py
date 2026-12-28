# -*- coding: utf-8 -*-
"""Perfis do site (/perfil/<nick>) e o %perfil: o que aparece, o que nunca aparece e quem pode ver."""
import json
import re
import time
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
from aiohttp.test_utils import TestClient, TestServer

from braybotinho import config
from braybotinho.cogs.interact import penis_length
from braybotinho.cogs.zoeira import farm_aura
from braybotinho.models import profile, shop
from braybotinho.models.user import UserModel
from braybotinho.services import dbd
from braybotinho.web.painel import SESSION_COOKIE, Painel, sign
from tests.conftest import run

SITE = "https://site.test"


@pytest.fixture
async def site(bot, monkeypatch):
    monkeypatch.setattr(config, "site_url", SITE)
    bot.photos_asked = []

    async def fetch_user(name=None, id=None):
        bot.photos_asked.append(id)
        return NS(id=id, name=name, profile_image=f"https://foto.test/{id}.png")

    monkeypatch.setattr(bot, "fetch_user", fetch_user)
    client = TestClient(TestServer(Painel(bot, secret="segredo", site_url=SITE, port=0).app))
    await client.start_server()
    yield client
    await client.close()


def login(client, user_id, name):
    client.session.cookie_jar.update_cookies({SESSION_COOKIE: sign({"id": user_id, "login": name, "exp": int(time.time()) + 60}, "segredo")})


async def ver(client, name):
    return await (await client.get("/painel/api/perfil", params={"nome": name})).json()


async def test_profile_shows_what_the_chat_shows_and_nothing_personal(site, bot):
    user = UserModel.create("8101", name="perfilada", last_message="segredo-mensagem", last_channel="segredo-canal")
    user.update_settings(badge="🦊", city="segredo-cidade")
    user.update_cookie(earnings=7)
    user.update_dungeon(main_class="MY1")
    user.add_pet(specie="abelha")
    user.add_reminder(user_id="8102", message="segredo-lembrete")
    user.join_ranking("penis", "canal")
    shop.add("8101", "penis", 2)
    farm_aura("8101", "perfilada", "canal", 500)
    p = await ver(site, "@Perfilada")
    assert p["situacao"] == "ok" and p["nome"] == "perfilada" and not p["meu"] and p["logado"] is None
    assert p["medidas"]["penis"]["cm"] == penis_length("perfilada") + 2 and p["medidas"]["penis"]["loja"] == 2
    assert p["medidas"]["boga"] is None  # nunca usou o comando
    assert p["aura"] == {"saldo": 500, "hoje": 500} and p["cookies"]["guardados"] == 7
    assert p["badge"] == "🦊" and p["foto"] == "https://foto.test/8101.png" and p["dungeon"]["nivel"] == 1 and len(p["pets"]) == 1
    assert "segredo" not in json.dumps(p) and "8101" not in json.dumps({k: v for k, v in p.items() if k != "foto"})
    await ver(site, "perfilada")
    assert bot.photos_asked == ["8101"]  # a foto fica guardada


async def test_private_profile_only_for_the_owner(site):
    UserModel.create("8111", name="reservada")
    login(site, "8111", "reservada")
    assert (await site.post("/painel/api/perfil", json={"privado": True})).status == 403  # sem Origin
    r = await site.post("/painel/api/perfil", json={"privado": True}, headers={"Origin": SITE})
    assert r.status == 200
    p = await ver(site, "reservada")
    assert p["situacao"] == "ok" and p["meu"] and p["privado"]
    login(site, "8112", "curiosa")
    assert await ver(site, "reservada") == {"logado": "curiosa", "situacao": "privado", "meu": False}


async def test_change_needs_login_and_valid_body(site):
    headers = {"Origin": SITE}
    assert (await site.post("/painel/api/perfil", json={"privado": True}, headers=headers)).status == 401
    login(site, "8113", "alguem")
    for body in ({"privado": "sim"}, {}, []):
        assert (await site.post("/painel/api/perfil", json=body, headers=headers)).status == 400


async def test_who_has_no_profile(site):
    farm_aura("8121", "soalvo", "canal", 100)  # foi alvo de um %aura, mas nunca usou o bot
    UserModel.create("kick:8122", name="dakick")
    for name in ("soalvo", "dakick", "ninguem"):
        assert (await ver(site, name))["situacao"] == "nao_existe"
    assert (await ver(site, ""))["situacao"] is None


async def test_unmention_starts_private_until_the_person_chooses():
    user = UserModel.create("8131", name="quieta")
    assert not profile.is_private("8131")
    user.update_settings(mention=False)
    assert profile.is_private("8131")
    profile.set_private("8131", False)
    user.update_settings(badge="🐢")  # regravar a ficha não perde a escolha
    assert not profile.is_private("8131")


async def test_private_partner_is_not_named(site):
    a, b = UserModel.create("8141", name="casada1"), UserModel.create("8142", name="casada2")
    a.marry(user_id="8142")
    b.marry(user_id="8141")
    assert (await ver(site, "casada1"))["casamentos"][0]["nome"] == "casada2"
    profile.set_private("8142", True)
    assert (await ver(site, "casada1"))["casamentos"][0]["nome"] is None


async def test_login_asks_no_permissions(site):
    r = await site.get("/painel/entrar?para=perfil", allow_redirects=False)
    assert "scope=&" in r.headers["Location"] and "-perfil" in r.headers["Location"]


async def test_login_comes_back_to_the_own_profile(site, http):
    from urllib.parse import parse_qs, urlparse

    http.add("id.twitch.tv/oauth2/token", {"access_token": "t", "refresh_token": "r"})
    http.add("id.twitch.tv/oauth2/validate", {"user_id": "8151", "login": "voltou"})
    r = await site.get("/painel/entrar?para=perfil", allow_redirects=False)
    state = parse_qs(urlparse(r.headers["Location"]).query)["state"][0]
    cookie = {"Cookie": f"painel_estado={state}"}
    r = await site.get("/painel/callback", params={"state": state, "code": "c"}, headers=cookie, allow_redirects=False)
    assert r.headers["Location"] == f"{SITE}/perfil/voltou"
    r = await site.get("/painel/callback", params={"state": state, "error": "x"}, headers=cookie, allow_redirects=False)
    assert r.headers["Location"] == f"{SITE}/perfil?erro=negado"


async def test_command(bot, monkeypatch):
    monkeypatch.setattr(config, "site_url", SITE)
    me = dict(author="dona", author_id="8161", user=True)
    assert f"{SITE}/perfil/dona" in (await run(bot, "perfil", **me))[0]
    assert "privado" in (await run(bot, "perfil", "privar", **me))[0]
    assert await run(bot, "perfil", "dona", author="outra", author_id="8162") == ["esse perfil é privado 🔒"]
    assert "público" in (await run(bot, "perfil", "abrir", **me))[0]
    assert f"{SITE}/perfil/dona" in (await run(bot, "perfil", "dona", author="outra", author_id="8162"))[0]
    assert "ainda não tem perfil" in (await run(bot, "perfil", "sumida"))[0]


# ---------------------------------------------------------------------- #
# dungeon, avatar e contas de jogos (v0.63.0)
# ---------------------------------------------------------------------- #

AVATAR = {part: 0 for part in profile.AVATAR_OPTIONS}


def test_avatar_options_match_the_drawings():
    source = Path("site/avatar.js").read_text(encoding="utf-8")
    drawn = {part: options.count('"') // 2 for part, options in re.findall(r'^    (\w+): \["[^"]+", \[(.*)\]\],$', source, re.M)}
    assert drawn == profile.AVATAR_OPTIONS


async def test_dungeon_card(site):
    user = UserModel.create("8201", name="heroina")
    user.update_dungeon(main_class="MX1")
    d = (await ver(site, "heroina"))["dungeon"]
    assert d["codigo"] == "MX1" and d["classe"] == "Maga" and (d["xp_inicio"], d["xp_fim"]) == (0, 125)
    assert d["proxima"] == {"classe": "Feiticeira", "nivel": 10}
    user.dungeons.level = 20  # o ramo só é escolhido no nível 30
    assert profile.dungeon_data(user.dungeons)["proxima"] == {"classe": "Alquimista ou Cleriga", "nivel": 30}
    user.dungeons.level, user.dungeons.sub_class = 75, "2"
    top = profile.dungeon_data(user.dungeons)
    assert top["classe"] == "Anjo" and top["fase"] == 6 and top["proxima"] is None


async def test_avatar_is_saved_only_by_the_owner_and_only_if_valid(site):
    UserModel.create("8211", name="artista")
    assert (await ver(site, "artista"))["avatar"] is None
    url, headers = "/painel/api/perfil/avatar", {"Origin": SITE}
    assert (await site.post(url, json=AVATAR, headers=headers)).status == 401
    login(site, "8211", "artista")
    assert (await site.post(url, json=AVATAR)).status == 403
    for wrong in ({}, {**AVATAR, "pele": 99}, {**AVATAR, "pele": -1}, {**AVATAR, "pele": True}, {**AVATAR, "pele": "<b>"}, {**AVATAR, "x": 0}):
        assert (await site.post(url, json=wrong, headers=headers)).status == 400
    assert (await site.post(url, json={**AVATAR, "cabelo": 3}, headers=headers)).status == 200
    assert (await ver(site, "artista"))["avatar"] == {**AVATAR, "cabelo": 3}


async def test_accounts(site, bot, monkeypatch):
    UserModel.create("8221", name="gamer")
    dbd_api = bot.get_command("dbd").component.dbd_api

    async def steam(text):
        if text == "naoexiste":
            raise dbd.NotFound(text)
        return {"id": "76561190000000001", "name": "Nome Verdadeiro", "public": True}

    monkeypatch.setattr(dbd_api, "profile", steam)
    url, headers = "/painel/api/perfil/contas", {"Origin": SITE}
    login(site, "8221", "gamer")
    for wrong in ({}, {"valorant": 1}, {"valorant": "a#br1", "outro": "x"}):
        assert (await site.post(url, json=wrong, headers=headers)).status == 400
    r = await site.post(url, json={"valorant": "semtag"}, headers=headers)
    assert r.status == 400 and "tag" in (await r.json())["erro"]
    # um erro numa conta não salva a outra pela metade
    assert (await site.post(url, json={"valorant": "nome#br1", "dbd": "naoexiste"}, headers=headers)).status == 400
    assert profile.accounts("8221")["valorant"] == ""
    assert (await site.post(url, json={"valorant": "nome#br1", "dbd": "steamcommunity.com/id/x"}, headers=headers)).status == 200
    assert profile.accounts("8221") == {"time": "", "valorant": "nome#br1", "smurf": "", "dbd": "76561190000000001"}
    p = await ver(site, "gamer")
    assert p["jogos"] == {"time": False, "valorant": True, "smurf": False, "dbd": True} and p["conta_valorant"] == "nome#br1"
    assert "7656" not in json.dumps(p)  # o perfil da Steam não aparece nem para o dono
    login(site, "8222", "outra")
    assert "conta_valorant" not in await ver(site, "gamer")


async def test_channel_accounts_are_the_default_until_the_person_removes_them():
    from braybotinho.ext.database import db

    db.execute("INSERT INTO channels (id, name, created_on, updated_on, valorant_id) VALUES ('8231', 'streamer', '2026-01-01', '2026-01-01', 'live#br1')")
    assert profile.accounts("8231")["valorant"] == "live#br1"
    profile.save_choice("8231", "valorant", "")
    assert profile.accounts("8231")["valorant"] == ""


async def test_games_route(site, bot, monkeypatch):
    user = UserModel.create("8241", name="jogadora")
    user.update_settings(team="Flamengo")
    profile.save_choice("8241", "valorant", "nome#br1")
    profile.save_choice("8241", "dbd_steam_id", "76561190000000002")
    monkeypatch.setattr(config, "henrik_key", "x")
    monkeypatch.setattr(config, "football_data_key", "x")
    calls = []

    async def riot(name, tag):
        calls.append(name)
        return {"name": name, "tag": tag, "tier": "Ouro 2", "rr": 40, "leaderboard": None, "peak": "Platina 1",
                "performance": {"kd": 1.234, "hs": 21}, "week": {"wins": 3, "losses": 1, "draws": 0, "rr": 38}}

    async def steam(text):
        return {"id": text, "name": "Nome Verdadeiro", "public": True}

    async def stats(steam_id):
        return {"playtime": 600, "survivor.escaped": 5, "killer.perfect_games": 2, "survivor.perfect_games": 1}, "steam"

    async def standings():
        raise LookupError("fora do ar")

    monkeypatch.setattr(bot.get_command("valorant").component.valorant_api, "profile", riot)
    monkeypatch.setattr(bot.get_command("dbd").component.dbd_api, "profile", steam)
    monkeypatch.setattr(bot.get_command("dbd").component.dbd_api, "stats", stats)
    monkeypatch.setattr(bot.get_command("time").component.football_api, "standings", standings)
    jogos = lambda name: site.get("/painel/api/perfil/jogos", params={"nome": name})
    g = await (await jogos("jogadora")).json()
    assert g["time"] == {"nome": "Flamengo", "situacao": "fora"}  # um serviço fora do ar não derruba os outros
    assert g["valorant"]["rank"] == "Ouro 2" and g["valorant"]["kd"] == 1.23 and g["valorant"]["semana"]["rr"] == 38
    assert g["dbd"]["horas"] == 10 and g["dbd"]["perfeitas"] == 3
    assert "Verdadeiro" not in json.dumps(g) and "7656" not in json.dumps(g)
    await jogos("jogadora")
    assert calls == ["nome"]  # fica guardado
    # abrir muitos perfis seguidos não gasta o limite que o chat usa
    for i in range(6):
        UserModel.create(f"825{i}", name=f"muitos{i}")
        profile.save_choice(f"825{i}", "valorant", f"conta{i}#br1")
        last = await (await jogos(f"muitos{i}")).json()
    assert len(calls) == 3 and last["valorant"] == {"conta": "conta5#br1", "situacao": "fora"}
    profile.set_private("8241", True)
    assert (await jogos("jogadora")).status == 404
    assert (await jogos("ninguem")).status == 404


async def test_team_card(bot, monkeypatch):
    from braybotinho.web.perfil_jogos import ProfileGames

    monkeypatch.setattr(config, "football_data_key", "x")
    fla = {"id": 1, "name": "CR Flamengo", "shortName": "Flamengo", "tla": "FLA", "crest": "https://crests.football-data.org/1.png"}
    sp = {"id": 2, "name": "São Paulo FC", "shortName": "São Paulo", "tla": "SAO"}
    api = bot.get_command("time").component.football_api

    async def standings():
        return {}, [{"team": fla, "position": 1, "points": 79, "won": 23, "draw": 10, "lost": 5}]

    async def team_matches(team_id, limit):
        return [{"homeTeam": fla, "awayTeam": sp, "score": {"winner": "HOME_TEAM"}}], {"homeTeam": sp, "awayTeam": fla, "utcDate": "2027-01-28T23:30:00Z"}

    monkeypatch.setattr(api, "standings", standings)
    monkeypatch.setattr(api, "team_matches", team_matches)
    team = (await ProfileGames(bot).load("Flamengo", "", ""))["time"]
    assert team["posicao"] == 1 and team["ultimos"] == "W"
    assert team["proximo"] == {"rival": "São Paulo", "em_casa": False, "quando": "28/01 20:30"}


async def test_minecraft_server_hides_numeric_addresses(site, bot, monkeypatch):
    UserModel.create("8261", name="minerador")
    channel = NS(id="8261", mc_server="mc.exemplo.net")
    monkeypatch.setitem(bot.channels, "minerador", channel)
    assert (await ver(site, "minerador"))["minecraft"] == "mc.exemplo.net"
    for address in ("203.0.113.9", "203.0.113.9:25565", "203.0.113.9:19132 bedrock"):
        channel.mc_server = address
        assert (await ver(site, "minerador"))["minecraft"] == ""


async def test_fan_position(site):
    from braybotinho.ext.database import db

    for user_id, count in (("8271", 900001), ("8272", 900002)):
        UserModel.create(user_id, name=f"fa{user_id}")
        db.execute("INSERT INTO fan_uses VALUES ('1', ?, '2026-12-28', 'x', ?)", (user_id, count))
    assert (await ver(site, "fa8272"))["lugar"] == 1 and (await ver(site, "fa8271"))["lugar"] == 2


async def test_smurf(site, bot, monkeypatch):
    from braybotinho.ext.database import db

    UserModel.create("8281", name="smurfada")
    db.execute("INSERT INTO channels (id, name, created_on, updated_on, valorant_id, valorant_smurf_id) "
               "VALUES ('8281', 'smurfada', '2026-01-01', '2026-01-01', 'main#br1', 'smurf#br1')")
    monkeypatch.setattr(config, "henrik_key", "x")

    async def riot(name, tag):
        return {"name": name, "tag": tag, "tier": "Ouro 2", "rr": 40, "leaderboard": None, "peak": "", "performance": None, "week": None}

    monkeypatch.setattr(bot.get_command("valorant").component.valorant_api, "profile", riot)
    jogos = lambda: site.get("/painel/api/perfil/jogos", params={"nome": "smurfada"})
    g = await (await jogos()).json()
    assert g["valorant"]["conta"] == "main#br1" and g["smurf"]["conta"] == "smurf#br1" and g["smurf"]["rank"] == "Ouro 2"
    assert "conta_smurf" not in await ver(site, "smurfada")
    login(site, "8281", "smurfada")
    url, headers = "/painel/api/perfil/contas", {"Origin": SITE}
    assert (await site.post(url, json={"smurf": "semtag"}, headers=headers)).status == 400
    assert (await site.post(url, json={"smurf": "outra#br2"}, headers=headers)).status == 200
    assert (await ver(site, "smurfada"))["conta_smurf"] == "outra#br2"
    assert (await site.post(url, json={"smurf": ""}, headers=headers)).status == 200
    assert (await (await jogos()).json())["smurf"] is None  # tirou do perfil, mesmo com a do canal salva
