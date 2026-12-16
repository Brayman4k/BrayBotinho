# -*- coding: utf-8 -*-
"""Comandos personalizados (v0.39.0): variáveis, %addcmd/%editcmd/%delcmd, a resposta no chat e o painel."""
import random
import time

import pytest
from aiohttp.test_utils import TestClient, TestServer

from braybotinho.models.custom_command import CustomCommand, custom_commands, render, valid_name
from braybotinho.web.painel import SESSION_COOKIE, Painel, sign
from tests.conftest import Ctx, run

SITE = "https://site.test"
POST = {"headers": {"Origin": SITE}}


@pytest.fixture
def canal(bot):
    from braybotinho.models.channel import ChannelModel

    channel = ChannelModel(id="321", name="canal")
    channel.save()
    custom_commands.forget("321")
    bot.channels["canal"] = channel
    yield channel
    bot.channels.pop("canal", None)
    channel.delete()
    custom_commands.forget("321")


def test_names_and_variables():
    assert valid_name("%Loja") == "loja" and valid_name("loja!") is None and valid_name("ação") is None and valid_name("a" * 26) is None
    c = CustomCommand("1", "abraco", "{usuario} abraçou {alvo} no {canal} ({contador}) {texto}", uses=3)
    assert render(c, user="ana", channel="bia", text="@Caio, oi") == "ana abraçou Caio no bia (3) @Caio, oi"
    assert render(c, user="ana", channel="bia") == "ana abraçou ana no bia (3)"
    random.seed(1)
    n = int(render(CustomCommand("1", "d", "{aleatorio:1-6}"), user="a", channel="b"))
    assert 1 <= n <= 6
    assert render(CustomCommand("1", "x", "{desconhecida} fica"), user="a", channel="b") == "{desconhecida} fica"


async def test_chat_management(bot, canal):
    assert await run(bot, "addcmd", "agenda", response="as lives são às 20h") == ["o %agenda foi criado ✅"]
    assert (await run(bot, "addcmd", "agenda", response="outra"))[0] == "o %agenda já existe, use %editcmd para mudar"
    assert (await run(bot, "addcmd", "cookie", response="x"))[0] == "já existe um comando do bot chamado %cookie"
    assert (await run(bot, "addcmd", "ação", response="x"))[0].startswith("o nome pode ter só")
    assert (await run(bot, "addcmd", "vazio"))[0].startswith("para usar: %addcmd")
    assert await run(bot, "editcmd", "agenda", response="nova loja") == ["o %agenda foi atualizado ✅"]
    assert (await run(bot, "editcmd", "nada", response="x"))[0] == "o %nada não existe, use %addcmd para criar"
    assert custom_commands.get("321", "agenda").response == "nova loja"
    assert await run(bot, "delcmd", "agenda") == ["o %agenda foi apagado"]
    assert await run(bot, "delcmd", "agenda") == ["o %agenda não existe"]


def chat(bot, text, author="ana", mod=False):
    ctx = Ctx(bot, channel="canal", author=author)
    ctx.message.content = text
    ctx.author.is_mod = mod
    ctx.author.is_broadcaster = False
    return ctx


async def test_custom_command_answers_in_the_chat(bot, canal):
    custom_commands.save("321", "carinho", "{usuario} abraçou {alvo} ({contador})", cooldown=30)
    ctx = chat(bot, "%carinho @bia")
    assert await bot.run_custom_command(ctx) is True and ctx.replies == ["ana abraçou bia (1)"]
    ctx = chat(bot, "%CARINHO")
    assert await bot.run_custom_command(ctx) is True and ctx.replies == []  # tempo de espera: fica quieto
    ctx = chat(bot, "%carinho", mod=True)
    assert await bot.run_custom_command(ctx) is True and ctx.replies == ["ana abraçou ana (2)"]  # mods não esperam
    assert await bot.run_custom_command(chat(bot, "%cookie")) is False  # comando do bot: segue o caminho normal
    assert await bot.run_custom_command(chat(bot, "%naoexiste")) is False
    assert await bot.run_custom_command(chat(bot, "oi %carinho")) is False

    custom_commands.save("321", "segredo", "só mods", cooldown=0, mod_only=True)
    ctx = chat(bot, "%segredo")
    assert await bot.run_custom_command(ctx) is True and ctx.replies == []
    ctx = chat(bot, "%segredo", mod=True)
    assert await bot.run_custom_command(ctx) is True and ctx.replies == ["só mods"]
    from braybotinho.ext.database import db

    custom_commands.forget("321")  # relê do banco: o contador foi gravado
    assert custom_commands.get("321", "carinho").uses == 2 and db.fetchone("SELECT uses FROM custom_commands WHERE name='carinho'")["uses"] == 2


@pytest.fixture
async def painel(bot, canal):
    p = Painel(bot, secret="segredo", site_url=SITE, port=0)
    client = TestClient(TestServer(p.app))
    await client.start_server()
    client.session.cookie_jar.update_cookies({SESSION_COOKIE: sign({"id": "321", "login": "canal", "exp": int(time.time()) + 60}, "segredo")})
    yield client
    await client.close()


async def test_custom_commands_in_the_panel(bot, painel):
    body = {"nome": "Redes", "resposta": "entra no discord.gg/x", "espera": 10, "so_mods": False, "novo": True}
    r = await painel.post("/painel/api/personalizado", json=body, **POST)
    assert (await r.json()) == {"ok": True, "comando": {"nome": "redes", "resposta": "entra no discord.gg/x", "espera": 10, "so_mods": False, "usos": 0}}
    r = await painel.post("/painel/api/personalizado", json=body, **POST)
    assert r.status == 400 and "já existe" in (await r.json())["motivo"]
    r = await painel.post("/painel/api/personalizado", json={**body, "resposta": "novo texto", "so_mods": True, "novo": False}, **POST)
    assert (await r.json())["comando"]["so_mods"] is True
    assert (await painel.post("/painel/api/personalizado", json={**body, "nome": "help", "novo": True}, **POST)).status == 400
    assert (await painel.post("/painel/api/personalizado", json={**body, "nome": "x", "espera": 99999, "novo": True}, **POST)).status == 400
    assert (await painel.post("/painel/api/personalizado", json={**body, "nome": "y", "resposta": "a" * 401, "novo": True}, **POST)).status == 400
    canal = (await (await painel.get("/painel/api/eu")).json())["canal"]
    assert [c["nome"] for c in canal["personalizados"]] == ["redes"] and "usuario" in canal["variaveis"]
    assert (await painel.post("/painel/api/personalizado/apagar", json={"nome": "redes"}, **POST)).status == 200
    assert (await painel.post("/painel/api/personalizado/apagar", json={"nome": "redes"}, **POST)).status == 404
    assert (await painel.post("/painel/api/personalizado/apagar", json={"nome": "redes"})).status == 403
