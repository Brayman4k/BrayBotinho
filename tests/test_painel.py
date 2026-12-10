# -*- coding: utf-8 -*-
import time
from types import SimpleNamespace as NS

import pytest
from aiohttp.test_utils import TestClient, TestServer

from braybotinho.web.painel import SESSION_COOKIE, Painel, sign, unsign
from tests.conftest import run

SITE = "https://site.test"


def test_sign_and_unsign():
    value = sign({"id": "1", "login": "ana", "exp": int(time.time()) + 60}, "segredo")
    assert unsign(value, "segredo")["login"] == "ana"
    assert unsign(value, "outro") is None
    assert unsign(value[:-2] + "00", "segredo") is None
    assert unsign(sign({"id": "1", "exp": int(time.time()) - 1}, "segredo"), "segredo") is None


@pytest.fixture
async def painel(bot):
    from braybotinho.models.channel import ChannelModel

    channel = ChannelModel.get_or_none("555") if hasattr(ChannelModel, "get_or_none") else None
    if channel is None:
        channel = ChannelModel(id="555", name="ana")
        channel.save()
    bot.channels["ana"] = channel
    p = Painel(bot, secret="segredo", site_url=SITE, port=0)
    client = TestClient(TestServer(p.app))
    await client.start_server()
    yield client
    await client.close()
    bot.channels.pop("ana", None)


def logged(client, user_id="555", login="ana"):
    client.session.cookie_jar.update_cookies({SESSION_COOKIE: sign({"id": user_id, "login": login, "exp": int(time.time()) + 60}, "segredo")})


async def test_painel_needs_login(painel):
    assert (await (await painel.get("/painel/api/eu")).json()) == {"logado": False}
    assert (await painel.post("/painel/api/ligado", json={"ligado": False}, headers={"Origin": SITE})).status == 401


async def test_painel_settings_change_the_channel(bot, painel):
    logged(painel)
    eu = await (await painel.get("/painel/api/eu")).json()
    assert eu["logado"] and eu["canal"]["nome"] == "ana" and eu["canal"]["ligado"] is True
    nomes = {c["nome"]: c for c in eu["canal"]["comandos"]}
    assert "cookie" in nomes and nomes["enable"]["fixo"] and "addapoio" not in nomes  # categoria escondida fica de fora
    # sem o Origin do site, nada muda
    assert (await painel.post("/painel/api/ligado", json={"ligado": False})).status == 403
    r = await painel.post("/painel/api/ligado", json={"ligado": False}, headers={"Origin": SITE})
    assert (await r.json()) == {"ligado": False} and bot.channels["ana"].online is False
    await painel.post("/painel/api/ligado", json={"ligado": True}, headers={"Origin": SITE})
    r = await painel.post("/painel/api/comando", json={"comando": "cookie", "ativo": False}, headers={"Origin": SITE})
    assert "cookie" in (await r.json())["desativados"] and "cookie" in bot.channels["ana"].commands_disabled
    r = await painel.post("/painel/api/comando", json={"comando": "cookie", "ativo": True}, headers={"Origin": SITE})
    assert "cookie" not in (await r.json())["desativados"]
    assert (await painel.post("/painel/api/comando", json={"comando": "disable", "ativo": False}, headers={"Origin": SITE})).status == 400


async def test_painel_rankings_without_authorization(painel):
    logged(painel)
    assert (await (await painel.get("/painel/api/bits?periodo=all")).json()) == {"autorizado": False}
    assert (await (await painel.get("/painel/api/presentes")).json()) == {"autorizado": False}
    assert (await painel.get("/painel/api/bits?periodo=seculo")).status == 400


async def test_painel_login_redirects_to_twitch(painel):
    r = await painel.get("/painel/entrar", allow_redirects=False)
    assert r.status == 302
    assert r.headers["Location"].startswith("https://id.twitch.tv/oauth2/authorize?")
    assert "redirect_uri=https://site.test/painel/callback" in r.headers["Location"]
    assert "scope=bits:read+channel:read:subscriptions" in r.headers["Location"]
    # volta sem o estado certo: não entra
    r = await painel.get("/painel/callback?code=x&state=errado", allow_redirects=False)
    assert r.headers["Location"] == f"{SITE}/painel?erro=sessao"


async def test_topbits_and_topsubgifts(bot, monkeypatch):
    canal = bot.get_command("topbits")._callback.__globals__
    assert (await run(bot, "topbits"))[0].startswith("o streamer ainda não liberou esse ranking")
    assert (await run(bot, "topsubgifts"))[0].startswith("o streamer ainda não liberou esse ranking")
    assert await run(bot, "topbits", option="decada") == ["para usar: %topbits <hoje|semana|mes|ano|geral>"]

    async def fake_bits(bot, channel_id, period="all", count=100):
        assert period == "month" and count == 5
        return [("Ana", 12000), ("Bia", 500)]

    async def fake_gifts(bot, channel_id):
        return [("Ana", 10), ("Bia", 2)], 12

    monkeypatch.setitem(canal, "top_bits", fake_bits)
    monkeypatch.setitem(canal, "top_gifters", fake_gifts)
    assert await run(bot, "topbits", option="mês") == ["quem mais deu bits do mês: 1º Ana 12.000 | 2º Bia 500 💎"]
    assert await run(bot, "topsubgifts") == ["quem mais presenteou os 12 subs de presente ativos: 1º Ana 10 | 2º Bia 2 🎁"]
