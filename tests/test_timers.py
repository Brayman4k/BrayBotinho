# -*- coding: utf-8 -*-
"""Mensagens automáticas (v0.40.0): quando saem e o painel."""
import time

import pytest
from aiohttp.test_utils import TestClient, TestServer

from braybotinho.models.timer import timers
from braybotinho.web.painel import SESSION_COOKIE, Painel, sign

SITE = "https://site.test"
POST = {"headers": {"Origin": SITE}}


@pytest.fixture
def canal(bot):
    from braybotinho.models.channel import ChannelModel

    channel = ChannelModel(id="654", name="vivo")
    channel.save()
    bot.channels["vivo"] = channel
    bot.joined["vivo"] = "sub"
    timers.forget()
    yield channel
    for timer in timers.of("654"):
        timers.delete("654", timer.id)
    bot.channels.pop("vivo", None)
    bot.joined.pop("vivo", None)
    channel.delete()


def test_when_timers_go_out(bot, canal):
    a = timers.save("654", "segue o canal!", interval=15, min_lines=5, live_only=True, enabled=True)
    b = timers.save("654", "use %comandos", interval=15, min_lines=0, live_only=False, enabled=True)
    timers.save("654", "desligada", interval=5, min_lines=0, live_only=False, enabled=False)
    assert bot.due_timers(0) == []  # a primeira vez só marca a hora
    assert bot.due_timers(14 * 60) == []  # ainda no intervalo
    # passou o intervalo: a que não depende da live sai; a outra espera o chat e a live
    assert [t.id for t, _ in bot.due_timers(15 * 60)] == [b.id]
    bot._chat_lines["654"] = 5
    assert bot.due_timers(16 * 60) == []  # fora do ar
    bot._live = {"654"}
    assert [t.id for t, c in bot.due_timers(17 * 60)] == [a.id]
    assert bot.due_timers(18 * 60) == []  # cada uma recomeça a contar
    # no máximo uma por canal por vez
    bot._chat_lines["654"] = 50
    assert len(bot.due_timers(40 * 60)) == 1 and len(bot.due_timers(41 * 60)) == 1
    canal.online = False  # bot pausado no canal: não fala
    assert bot.due_timers(90 * 60) == []
    canal.online = True


async def test_send_timers_renders_and_sends(bot, canal, monkeypatch):
    sent = []

    async def send_to(name, content):
        sent.append((name, content))

    monkeypatch.setattr(bot, "send_to", send_to)
    timer = timers.save("654", "boas-vindas ao {canal}!", interval=5, min_lines=0, live_only=False, enabled=True)
    bot._timer_state[timer.id] = (-10 ** 6, 0)
    await bot.send_timers()
    assert sent == [("vivo", "boas-vindas ao vivo!")]


@pytest.fixture
async def painel(bot, canal):
    p = Painel(bot, secret="segredo", site_url=SITE, port=0)
    client = TestClient(TestServer(p.app))
    await client.start_server()
    client.session.cookie_jar.update_cookies({SESSION_COOKIE: sign({"id": "654", "login": "vivo", "exp": int(time.time()) + 60}, "segredo")})
    yield client
    await client.close()


async def test_timers_in_the_panel(painel):
    body = {"mensagem": "segue o canal", "intervalo": 30, "linhas": 10, "so_ao_vivo": False, "ativa": True}
    d = await (await painel.post("/painel/api/automatica", json=body, **POST)).json()
    assert d["ok"] and d["automatica"] == {"id": d["automatica"]["id"], "mensagem": "segue o canal", "intervalo": 30, "linhas": 10, "so_ao_vivo": False, "ativa": True}
    id = d["automatica"]["id"]
    d = await (await painel.post("/painel/api/automatica", json={**body, "id": id, "ativa": False}, **POST)).json()
    assert d["automatica"]["ativa"] is False and timers.get("654", id).enabled is False
    assert (await painel.post("/painel/api/automatica", json={**body, "intervalo": 7}, **POST)).status == 400
    assert (await painel.post("/painel/api/automatica", json={**body, "mensagem": " "}, **POST)).status == 400
    assert (await painel.post("/painel/api/automatica", json={**body, "id": 999999}, **POST)).status == 404
    assert (await painel.post("/painel/api/automatica", json=body)).status == 403
    canal = (await (await painel.get("/painel/api/eu")).json())["canal"]
    assert [a["id"] for a in canal["automaticas"]] == [id] and 15 in canal["intervalos"]
    assert (await painel.post("/painel/api/automatica/apagar", json={"id": id}, **POST)).status == 200
    assert (await painel.post("/painel/api/automatica/apagar", json={"id": id}, **POST)).status == 404
