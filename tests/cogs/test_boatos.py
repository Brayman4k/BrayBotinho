# -*- coding: utf-8 -*-
import json
from types import SimpleNamespace as NS

from tests.conftest import run


def test_gossip_parts():
    data = json.load(open("braybotinho/data/boatos.json", encoding="utf-8"))
    assert len(data["fontes"]) >= 20 and len(data["fatos"]) >= 50 and data["finais"]
    assert all(fact.startswith("@{nome} ") for fact in data["fatos"])
    assert len(set(data["fatos"])) == len(data["fatos"])


async def test_boatos_picks_someone_from_the_chat(bot, monkeypatch):
    monkeypatch.setattr(bot, "get_recent_chatters", lambda channel, within: {"201": "zezinho", "100": "fulano", str(bot.bot_id): bot.nick})
    replies = await run(bot, "boatos", author="fulano", author_id="100")
    assert "@zezinho " in replies[0] and "@fulano" not in replies[0]


async def test_boatos_with_nobody_around(bot, monkeypatch):
    monkeypatch.setattr(bot, "get_recent_chatters", lambda channel, within: {"100": "fulano"})
    cog = bot.get_command("boatos").component
    cog._viewers.clear()

    async def no_viewers(ctx):  # bot sem moderador: a Twitch não dá a lista
        return {}

    monkeypatch.setattr(cog, "channel_viewers", no_viewers)
    assert await run(bot, "boatos", author="fulano", author_id="100") == [
        "o chat está quieto demais, não tem ninguém para virar fofoca agora 🤫"
    ]


async def test_boatos_about_someone_and_mention_opt_out(bot, monkeypatch):
    from braybotinho.models.user import UserModel

    async def fetch_user(name=None, id=None):
        return {"ciclano": NS(id=601, name="ciclano"), "quieto": NS(id=602, name="quieto")}.get(name)

    monkeypatch.setattr(bot, "fetch_user", fetch_user)
    quiet = UserModel.get_or_create("602", name="quieto")
    quiet.update_settings(mention=False)
    assert "@ciclano " in (await run(bot, "boatos", name="ciclano"))[0]
    assert (await run(bot, "boatos", name="ninguem"))[0] == "não achei ninguém chamado @ninguem na Twitch"
    assert (await run(bot, "boatos", name="quieto"))[0] == "esse usuário optou por não permitir ser mencionado"
    assert (await run(bot, "boatos", name=bot.nick))[0] == "dizem que eu sou um bot... mas isso é só boato 🤖"


async def test_boatos_picks_a_viewer_when_the_chat_is_quiet(bot, monkeypatch):
    monkeypatch.setattr(bot, "get_recent_chatters", lambda channel, within: {"100": "fulano"})
    cog = bot.get_command("boatos").component

    async def viewers(ctx):
        return {"100": "fulano", "301": "nightbot", "302": "StreamElements", "303": "meu_robot", "304": "lurker_quieto",
                str(bot.bot_id): bot.nick}

    monkeypatch.setattr(cog, "channel_viewers", viewers)
    for _ in range(10):
        reply = (await run(bot, "boatos", author="fulano", author_id="100"))[0]
        assert "@lurker_quieto " in reply


async def test_channel_viewers_without_moderator(bot, monkeypatch):
    from tests.conftest import Ctx

    cog = bot.get_command("boatos").component
    cog._viewers.clear()

    class Broadcaster:
        async def fetch_chatters(self, **kwargs):
            raise RuntimeError("403: o bot não é moderador")

    monkeypatch.setattr(bot, "create_partialuser", lambda *args, **kwargs: Broadcaster())
    assert await cog.channel_viewers(Ctx(bot)) == {}


def test_known_bots():
    from braybotinho.cogs.interact import is_known_bot

    assert is_known_bot("Nightbot") and is_known_bot("sery_bot") and is_known_bot("qualquercoisabot")
    assert not is_known_bot("fulano") and not is_known_bot("robotica_fan")
