# -*- coding: utf-8 -*-
"""Etapa 1 do painel (v0.38.0): categorias, jogos para todos, Minecraft, limites por comando, sugestões e o botão de
colocar o bot no canal."""
import time

import pytest
from aiohttp.test_utils import TestClient, TestServer

from braybotinho.web.painel import SESSION_COOKIE, Painel, sign
from tests.conftest import Ctx

SITE = "https://site.test"
POST = {"headers": {"Origin": SITE}}


@pytest.fixture
async def painel(bot):
    from braybotinho.models.channel import ChannelModel

    channel = ChannelModel(id="777", name="bia")
    channel.save()
    bot.channels["bia"] = channel
    p = Painel(bot, secret="segredo", site_url=SITE, port=0)
    client = TestClient(TestServer(p.app))
    await client.start_server()
    yield client
    await client.close()
    bot.channels.pop("bia", None)
    channel.delete()


def logged(client, user_id="777", login="bia"):
    client.session.cookie_jar.update_cookies({SESSION_COOKIE: sign({"id": user_id, "login": login, "exp": int(time.time()) + 60}, "segredo")})


async def test_eu_shows_the_new_settings(painel):
    logged(painel)
    canal = (await (await painel.get("/painel/api/eu")).json())["canal"]
    categorias = {c["id"]: c for c in canal["categorias"]}
    assert categorias["Game"]["nome"] == "Jogos" and categorias["Game"]["ativa"] and not categorias["Game"]["fixa"]
    assert categorias["Settings"]["fixa"] and categorias["Misc"]["fixa"] and "Apoio" not in categorias
    assert canal["jogos_todos"] is False and canal["minecraft"] == "" and canal["limites"] == {} and canal["usos_hoje"] == {}
    assert {c["nome"]: c["grupo"] for c in canal["comandos"]}["quempokemon"] == "Game"


async def test_category_switch(bot, painel):
    logged(painel)
    assert (await painel.post("/painel/api/categoria", json={"categoria": "Game", "ativa": False})).status == 403  # sem Origin
    r = await painel.post("/painel/api/categoria", json={"categoria": "Game", "ativa": False}, **POST)
    assert (await r.json())["desligadas"] == ["Game"]
    ctx = Ctx(bot, channel="bia")
    ctx.command = bot.get_command("pokequiz")
    assert bot.is_enabled(ctx) is False
    assert bot.is_enabled(ctx, "cookie") is True and bot.is_enabled(ctx, "pokequiz") is False
    await painel.post("/painel/api/categoria", json={"categoria": "Game", "ativa": True}, **POST)
    assert bot.is_enabled(ctx) is True
    assert (await painel.post("/painel/api/categoria", json={"categoria": "Settings", "ativa": False}, **POST)).status == 400
    assert (await painel.post("/painel/api/categoria", json={"categoria": "Nada", "ativa": False}, **POST)).status == 404


async def test_games_for_everyone(bot, painel):
    logged(painel)
    game = bot.get_command("pokequiz").component
    ctx = Ctx(bot, channel="bia", author="visitante", author_id="900")
    ctx.author.is_mod = ctx.author.is_broadcaster = False
    assert await type(game).cog_guard(game, ctx) is False
    r = await painel.post("/painel/api/jogos", json={"todos": True}, **POST)
    assert (await r.json()) == {"todos": True} and bot.channels["bia"].games_everyone is True
    assert await type(game).cog_guard(game, ctx) is True
    from braybotinho.models.channel import ChannelModel

    assert ChannelModel.get("777").games_everyone is True  # ficou gravado


async def test_channel_language(bot, painel):
    logged(painel)
    r = await painel.post("/painel/api/idioma", json={"idioma": "en"}, **POST)
    assert (await r.json()) == {"idioma": "en"} and bot.channels["bia"].language == "en"
    for wrong in ("xx", "", None, ["en"]):
        assert (await painel.post("/painel/api/idioma", json={"idioma": wrong}, **POST)).status == 400
    from braybotinho.models.channel import ChannelModel

    assert ChannelModel.get("777").language == "en"


async def test_minecraft_server(bot, painel):
    logged(painel)
    r = await painel.post("/painel/api/minecraft", json={"servidor": "Play.Server.net", "bedrock": True}, **POST)
    assert (await r.json()) == {"ok": True, "minecraft": "play.server.net bedrock"}
    assert bot.channels["bia"].mc_server == "play.server.net bedrock"
    assert (await painel.post("/painel/api/minecraft", json={"servidor": "não é servidor"}, **POST)).status == 400
    r = await painel.post("/painel/api/minecraft", json={"servidor": ""}, **POST)
    assert (await r.json())["minecraft"] == "" and bot.channels["bia"].mc_server is None


async def test_limits_from_the_panel(bot, painel):
    logged(painel)
    r = await painel.post("/painel/api/limite", json={"comando": "p", "espera": 30, "maximo": 2}, **POST)
    assert (await r.json()) == {"comando": "pergunta", "espera": 30, "maximo": 2}
    assert bot.channels["bia"].limits == {"pergunta": {"cooldown": 30, "daily_max": 2}}
    assert (await painel.post("/painel/api/limite", json={"comando": "pergunta", "espera": -1}, **POST)).status == 400
    assert (await painel.post("/painel/api/limite", json={"comando": "pergunta", "maximo": "muito"}, **POST)).status == 400
    assert (await painel.post("/painel/api/limite", json={"comando": "enable", "maximo": 3}, **POST)).status == 400
    r = await painel.post("/painel/api/limite", json={"comando": "pergunta", "espera": 0, "maximo": 0}, **POST)
    assert (await r.json())["maximo"] == 0 and bot.channels["bia"].limits == {}


async def test_daily_max_and_cooldown_in_the_chat(bot, painel):
    channel = bot.channels["bia"]
    channel.set_limit("pergunta", cooldown=0, daily_max=2)

    def ctx_for(author="ana", mod=False):
        ctx = Ctx(bot, channel="bia", author=author)
        ctx.author.is_mod = mod
        ctx.author.is_broadcaster = False
        ctx.command = bot.get_command("pergunta")
        return ctx

    for _ in range(2):
        ctx = ctx_for()
        assert await bot.within_limits(ctx) is True
        bot.record_use(ctx)
    ctx = ctx_for()
    assert await bot.within_limits(ctx) is False
    assert ctx.replies == ["o %pergunta já foi usado 2 vezes hoje neste canal, que é o limite do dia. Volta amanhã!"]
    ctx = ctx_for("outro")
    assert await bot.within_limits(ctx) is False and ctx.replies == []  # o aviso sai uma vez só por dia
    assert await bot.within_limits(ctx_for(mod=True)) is True  # mods e o streamer não têm limite

    channel.set_limit("pergunta", cooldown=30, daily_max=0)
    ctx = ctx_for()
    assert await bot.within_limits(ctx) is False and ctx.replies[0].startswith("o %pergunta pode ser usado de novo neste canal daqui a")
    ctx = ctx_for("outro")
    assert await bot.within_limits(ctx) is False and ctx.replies == []
    bot._last_use[(channel.id, "pergunta")] -= 31
    assert await bot.within_limits(ctx_for()) is True

    # os usos de hoje vão para o banco e aparecem no painel
    from braybotinho.ext.usage import usage

    usage.flush()
    from braybotinho.ext.database import db

    row = db.fetchone("SELECT count FROM command_usage WHERE channel_id = ? AND command = ?", (channel.id, "pergunta"))
    assert row["count"] == 2
    logged(painel)
    canal = (await (await painel.get("/painel/api/eu")).json())["canal"]
    assert canal["usos_hoje"] == {"pergunta": 2} and canal["limites"] == {"pergunta": {"espera": 30, "maximo": 0}}


async def test_suggestions_only_for_the_owner(bot, painel):
    from braybotinho.models.suggestion import add_suggestion

    id = add_suggestion(user_id="1", name="ana", channel="bia", content="mais jogos")
    logged(painel)
    assert (await (await painel.get("/painel/api/eu")).json())["dono"] is False
    assert (await painel.get("/painel/api/sugestoes")).status == 403
    assert (await painel.post("/painel/api/sugestao", json={"id": id, "lida": True}, **POST)).status == 403
    logged(painel, user_id="46", login="dev")
    assert (await (await painel.get("/painel/api/eu")).json())["dono"] is True
    lista = (await (await painel.get("/painel/api/sugestoes")).json())["lista"]
    assert any(s["id"] == id and s["texto"] == "mais jogos" and s["tipo"] == "sugestao" for s in lista)
    assert (await painel.post("/painel/api/sugestao", json={"id": id, "lida": True}, **POST)).status == 200
    assert all(s["id"] != id for s in (await (await painel.get("/painel/api/sugestoes")).json())["lista"])
    assert any(s["id"] == id and s["lida"] for s in (await (await painel.get("/painel/api/sugestoes?todas=1")).json())["lista"])
    assert (await painel.post("/painel/api/sugestao", json={"id": 999999}, **POST)).status == 404


async def test_add_bot_from_the_panel(bot, painel, monkeypatch):
    joined = []

    async def followers(user_id):
        return {"888": 10}.get(str(user_id), 120)

    async def join_channel(channel):
        joined.append(channel.name)
        bot.joined[channel.name] = "sub"
        return True

    monkeypatch.setattr(bot, "follower_total", followers)
    monkeypatch.setattr(bot, "join_channel", join_channel)
    logged(painel, user_id="888", login="pequeno")
    assert (await painel.post("/painel/api/adicionar", json={})).status == 403
    r = await painel.post("/painel/api/adicionar", json={}, **POST)
    assert (await r.json()) == {"ok": False, "motivo": "seguidores", "minimo": 50, "seguidores": 10} and joined == []

    logged(painel, user_id="889", login="grande")
    assert (await (await painel.post("/painel/api/adicionar", json={}, **POST)).json()) == {"ok": True}
    assert joined == ["grande"] and bot.channels["grande"].id == "889"
    eu = await (await painel.get("/painel/api/eu")).json()
    assert eu["canal"]["nome"] == "grande"
    assert (await (await painel.post("/painel/api/adicionar", json={}, **POST)).json()) == {"ok": True, "ja_estava": True}
    bot.channels.pop("grande").delete()
    bot.joined.pop("grande", None)


async def test_channel_stats(bot, painel):
    from braybotinho.ext.database import db
    from braybotinho.ext.usage import channel_stats, usage

    today = usage.today()
    usage.record("7781", "cookie")
    usage.record("7781", "cookie")
    usage.record("7781", "dado")
    for _ in range(3):
        usage.record_message("7781", "1", "ana")
    usage.record_message("7781", "2", "bia")
    db.execute("INSERT INTO chat_messages VALUES ('7781', '1', '2020-01-01', 'ana', 99)")  # fora do período
    stats = await __import__("asyncio").to_thread(lambda: (usage.flush(), channel_stats("7781", 7, today))[1])
    assert len(stats["dias"]) == 7 and stats["dias"][-1] == {"dia": today, "usos": 3, "mensagens": 4}
    assert stats["comandos"] == [("cookie", 2), ("dado", 1)] and stats["chat"] == [("ana", 3), ("bia", 1)]
    assert stats["totais"] == {"usos": 3, "mensagens": 4, "pessoas": 2} and stats["desde"] == "2020-01-01"
    logged(painel)
    d = await (await painel.get("/painel/api/estatisticas?dias=30")).json()
    assert len(d["dias"]) == 30 and set(d) == {"dias", "comandos", "chat", "totais", "desde", "canal"}
    assert (await painel.get("/painel/api/estatisticas?dias=5")).status == 400
    logged(painel, user_id="999", login="semcanal")
    assert (await painel.get("/painel/api/estatisticas")).status == 401


async def test_stats_by_channel_only_for_the_owner(bot, painel):
    from braybotinho.ext.usage import usage

    usage.record("777", "cookie")
    usage.record_message("777", "5", "caio")
    logged(painel)
    d = await (await painel.get("/painel/api/estatisticas")).json()
    assert d["canal"] == "777" and "canais" not in d and "por_canal" not in d
    assert (await painel.get("/painel/api/estatisticas?canal=todos")).status == 403
    assert (await painel.get("/painel/api/estatisticas?canal=777")).status == 403
    logged(painel, user_id="46", login="dev")
    d = await (await painel.get("/painel/api/estatisticas?canal=777")).json()
    assert d["canal"] == "777" and ["777", "bia"] in d["canais"] and "por_canal" not in d
    assert d["totais"]["usos"] >= 1 and ["caio", 1] in d["chat"]
    d = await (await painel.get("/painel/api/estatisticas?canal=todos")).json()
    bia = next(c for c in d["por_canal"] if c[0] == "bia")
    assert d["canal"] == "todos" and bia[1] >= 1 and bia[2] >= 1
    assert d["totais"]["usos"] >= bia[1]
    assert (await painel.get("/painel/api/estatisticas?canal=123456")).status == 404
