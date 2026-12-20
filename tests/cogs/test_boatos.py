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
