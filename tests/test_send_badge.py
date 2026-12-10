# -*- coding: utf-8 -*-
from types import SimpleNamespace as NS

import twitchio


class FakeChannel:
    """Canal falso: o token do app só passa onde o bot é moderador."""

    def __init__(self, id: str, *, mod: bool) -> None:
        self.id, self.name, self.mod, self.calls = id, f"canal{id}", mod, []

    async def send_message(self, content, *, sender, token_for, reply_to_message_id=None):
        self.calls.append("app" if token_for is None else "usuario")
        if token_for is None and not self.mod:
            raise twitchio.HTTPException("Forbidden", route=None, status=403, extra={"message": "sem channel:bot"})
        return NS(sent=True)


async def test_app_token_where_the_bot_is_mod(bot, monkeypatch):
    from braybotinho import config

    monkeypatch.setattr(config, "send_interval", 0)
    channel = FakeChannel("10", mod=True)
    await bot.send_chat(channel, "oi")
    assert channel.calls == ["app"]  # selo de Chat Bot


async def test_falls_back_to_user_token_and_remembers(bot, monkeypatch):
    from braybotinho import config

    monkeypatch.setattr(config, "send_interval", 0)
    channel = FakeChannel("20", mod=False)
    await bot.send_chat(channel, "oi")
    await bot.send_chat(channel, "de novo")
    assert channel.calls == ["app", "usuario", "usuario"]  # a 2ª mensagem já vai direto pelo token de usuário


async def test_own_channel_and_switch_off_use_user_token(bot, monkeypatch):
    from braybotinho import config

    monkeypatch.setattr(config, "send_interval", 0)
    own = FakeChannel(str(bot.bot_id), mod=True)
    await bot.send_chat(own, "oi")
    assert own.calls == ["usuario"]
    monkeypatch.setattr(config, "chat_badge", False)
    other = FakeChannel("30", mod=True)
    await bot.send_chat(other, "oi")
    assert other.calls == ["usuario"]
