# -*- coding: utf-8 -*-
"""%ed só ouve quem chamou e não abre outra dungeon com "%ed 1"; a forca mostra a palavra no fim."""
import asyncio
from types import SimpleNamespace as NS

from tests.conftest import Ctx


def chat(text: str, *, author: str, author_id: str, channel: str = "canal"):
    return NS(content=text, author=NS(name=author, id=author_id), channel=NS(name=channel))


async def test_dungeon_only_listens_to_who_called(bot, monkeypatch):
    from braybotinho.models.user import UserModel

    cog = bot.get_command("ed").component
    seen = []

    async def fake_wait(check, *, timeout):
        messages = [chat("1", author="outro", author_id="2"), chat("2", author="outro", author_id="2", channel="canal"),
                    chat("%ed 2", author="dono", author_id="9200")]
        for message in messages:
            seen.append(bool(check(message)))
            if check(message):
                return message
        raise asyncio.TimeoutError

    monkeypatch.setattr(bot, "wait_for_message", fake_wait)
    user = UserModel.get_or_create("9200", name="dono")
    user.update_dungeon(main_class="gu")
    ctx = Ctx(bot, author="dono", author_id="9200")
    ctx.user = user
    command = bot.get_command("ed")
    await command._callback(cog, ctx)
    assert seen == [False, False, True]
    assert ctx.replies[-1].endswith("XP") or "XP e alcançou" in ctx.replies[-1]

    # o "%ed 2" da resposta chega como um comando novo logo depois: não abre outra dungeon nem avisa nada
    again = Ctx(bot, author="dono", author_id="9200")
    again.user = user
    await command._callback(cog, again)
    assert again.replies == []


async def test_hangman_shows_the_word_when_time_runs_out(bot, monkeypatch):
    games = bot.get_command("forca")._callback.__globals__
    monkeypatch.setitem(games, "random_line_from_txt", lambda path: "abacaxi")

    async def fake_wait(check, *, timeout):
        assert timeout == games["HANGMAN_WAIT"] == 60
        raise asyncio.TimeoutError

    monkeypatch.setattr(bot, "wait_for_message", fake_wait)
    ctx = Ctx(bot, author="fulano", author_id="1")
    ctx.author.is_mod = True
    command = bot.get_command("forca")
    await command._callback(command.component, ctx)
    assert ctx.replies[-1] == 'acabou o tempo, ninguém descobriu a palavra... era "abacaxi"'


async def test_hangman_shows_the_word_when_tries_run_out(bot, monkeypatch):
    games = bot.get_command("forca")._callback.__globals__
    monkeypatch.setitem(games, "random_line_from_txt", lambda path: "abacaxi")
    letters = iter("zyuwq")

    async def fake_wait(check, *, timeout):
        return chat(next(letters), author="ciclano", author_id="3")

    monkeypatch.setattr(bot, "wait_for_message", fake_wait)
    ctx = Ctx(bot, author="fulano", author_id="1")
    command = bot.get_command("forca")
    await command._callback(command.component, ctx)
    assert ctx.replies[-1].endswith('fim de jogo! a palavra era "abacaxi"')
