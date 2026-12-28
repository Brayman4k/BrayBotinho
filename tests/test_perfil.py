# -*- coding: utf-8 -*-
"""Perfis do site (/perfil/<nick>) e o %perfil: o que aparece, o que nunca aparece e quem pode ver."""
import json
import time
from types import SimpleNamespace as NS

import pytest
from aiohttp.test_utils import TestClient, TestServer

from braybotinho import config
from braybotinho.cogs.interact import penis_length
from braybotinho.cogs.zoeira import farm_aura
from braybotinho.models import profile, shop
from braybotinho.models.user import UserModel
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
