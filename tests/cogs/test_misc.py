# -*- coding: utf-8 -*-
from types import SimpleNamespace as NS

from tests.conftest import run


async def test_botinfo_counts_commands_without_aliases(bot):
    reply = (await run(bot, "botinfo"))[0]
    commands = len({command.name for command in bot.commands.values()})
    assert f"com {commands} comandos" in reply
    assert commands < len(bot.commands)  # o total com atalhos é maior
    assert reply.startswith("estou conectado em 0 canais")


async def test_simple_replies(bot):
    assert await run(bot, "invite") == ["basta enviar: %join"]
    assert await run(bot, "ping") == ["pong 🏓"]
    assert await run(bot, "site") == ["ainda não tenho site"]
    assert (await run(bot, "uptime"))[0].startswith("eu estou ligado há")


async def test_help(bot):
    assert (await run(bot, "help"))[0].startswith("categorias:")
    assert await run(bot, "help", content="%abraco") == ["%hug (%abraco, %abraço): dê um abraço em alguém do chat"]
    assert (await run(bot, "help", content="comando-que-nao-existe"))[0].startswith("categorias:")


async def test_bug_and_suggest_without_discord(bot):
    from braybotinho.models.suggestion import list_suggestions

    assert await run(bot, "bug", content="quebrou") == ["seu bug foi reportado 🐛"]
    assert await run(bot, "suggest", content="ideia") == ["sua sugestão foi anotada 💡"]
    assert await run(bot, "suggest") == ["para usar: %suggest <sua sugestão>"]
    guardadas = list_suggestions()
    assert [(s["tipo"], s["texto"], s["nome"], s["canal"]) for s in guardadas[:2]] == [
        ("sugestao", "ideia", "fulano", "canal"), ("bug", "quebrou", "fulano", "canal")]


async def test_bug_with_discord(bot, http, monkeypatch):
    misc = bot.get_command("bug").component
    monkeypatch.setattr(misc.discord, "url", "https://discord.test/webhook")
    http.add("discord.test/webhook", status=204)
    assert await run(bot, "bug", content="quebrou") == ["seu bug foi reportado 🐛"]
    assert http.calls[-1].json["content"] == "[bug em canal] quebrou"
    # o Discord fora do ar não perde a sugestão
    http.add("discord.test/webhook", status=500)
    assert await run(bot, "suggest", content="outra") == ["sua sugestão foi anotada 💡"]


async def test_apoiar(bot, monkeypatch):
    from braybotinho.ext.config import config

    monkeypatch.setattr(config, "support_pix", "")
    monkeypatch.setattr(config, "support_url", "")
    assert "ainda não há uma forma de apoiar" in (await run(bot, "pix"))[0]
    monkeypatch.setattr(config, "support_pix", "chave-teste")
    monkeypatch.setattr(config, "support_url", "https://exemplo.test/doar")
    reply = (await run(bot, "apoiar"))[0]
    assert "Pix: chave-teste" in reply and "https://exemplo.test/doar" in reply
    for alias in ("apoio", "pix", "doar", "doacao", "donate"):
        assert bot.get_command(alias).name == "apoiar"


class Followers:
    def __init__(self, total, items):
        self.total = total
        self._items = items

    @property
    def followers(self):
        async def generator():
            for item in self._items:
                yield item
        return generator()


def broadcaster(*, moderator: bool, follows: bool, total: int = 100):
    import datetime

    async def fetch_followers(first=1, token_for=None, user=None):
        if not moderator:
            return Followers(total, [])
        followed = NS(followed_at=datetime.datetime(2024, 1, 1, tzinfo=datetime.timezone.utc))
        if user:
            return Followers(total, [followed] if follows else [])
        return Followers(total, [followed] if total else [])

    return NS(name="canal", id="2", fetch_followers=fetch_followers)


async def followage_reply(bot, monkeypatch, channel):
    async def fetch_user(name=None, id=None):
        return channel if name == "canal" else NS(name=name, id="9")

    monkeypatch.setattr(bot, "fetch_user", fetch_user)
    return (await run(bot, "followage"))[0]


async def test_followage_as_moderator(bot, monkeypatch):
    reply = await followage_reply(bot, monkeypatch, broadcaster(moderator=True, follows=True))
    assert reply.startswith("você seguiu @canal em 01/01/2024 (há ")
    assert "não segue" in await followage_reply(bot, monkeypatch, broadcaster(moderator=True, follows=False))


async def test_followage_without_moderator_asks_for_it(bot, monkeypatch):
    reply = await followage_reply(bot, monkeypatch, broadcaster(moderator=False, follows=True))
    assert "preciso ser moderador" in reply and "/mod braybotinho" in reply


async def test_followage_channel_without_followers(bot, monkeypatch):
    reply = await followage_reply(bot, monkeypatch, broadcaster(moderator=False, follows=False, total=0))
    assert "não segue" in reply
