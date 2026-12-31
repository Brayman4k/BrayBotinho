# -*- coding: utf-8 -*-
from datetime import datetime

import pytest

from tests.conftest import run


@pytest.fixture
def at(bot, monkeypatch):
    """Congela o "agora" (em UTC) do cookie diário, no módulo que o bot carregou e no modelo."""
    import braybotinho.cogs.cookie as cookie
    import braybotinho.models.user as user

    loaded = bot.get_command("fornada")._callback.__globals__

    def freeze(when: datetime):
        monkeypatch.setattr(cookie, "utcnow", lambda: when)
        monkeypatch.setattr(user, "utcnow", lambda: when)
        monkeypatch.setitem(loaded, "utcnow", lambda: when)

    return freeze


@pytest.mark.parametrize("now, hour, left", [
    (datetime(2026, 12, 10, 21, 45), "21h", "2h15min"),  # 18h45 em Brasília
    (datetime(2026, 12, 10, 23, 0), "21h", "1h"),
    (datetime(2026, 12, 10, 23, 59, 30), "21h", "1min"),
    (datetime(2026, 12, 10, 1, 0), "21h", "23h"),
])
def test_next_batch(at, now, hour, left):
    from braybotinho.cogs.cookie import next_batch

    at(now)
    assert next_batch() == (hour, left)


async def test_daily_used_says_when_the_next_batch_comes(bot, at):
    at(datetime(2026, 12, 10, 21, 45))
    assert await run(bot, "fornada", author="forneiro", author_id="f1", user=True) == [
        "seu cookie diário está fresquinho esperando você: use %cookie, %stock, %gift ou %sm. A fornada seguinte sai às 21h 🥠"
    ]
    assert await run(bot, "stock", author="forneiro", author_id="f1", user=True) == ["você estocou seu cookie diário"]
    expected = "você já usou seu cookie diário, a próxima fornada sai às 21h (daqui 2h15min) ⌛"
    assert await run(bot, "stock", author="forneiro", author_id="f1", user=True) == [expected]
    assert await run(bot, "fornada", author="forneiro", author_id="f1", user=True) == [
        "a próxima fornada sai às 21h (daqui 2h15min) ⌛ Você tem 1 cookie no estoque."
    ]
    at(datetime(2026, 12, 11, 0, 5))  # 21h05 em Brasília: saiu a fornada nova
    assert await run(bot, "stock", author="forneiro", author_id="f1", user=True) == ["você estocou seu cookie diário"]


async def test_only_the_owner_gives_as_many_cookies_as_wanted(bot, monkeypatch):
    from types import SimpleNamespace as NS

    from braybotinho import config
    from braybotinho.models.user import UserModel

    monkeypatch.setattr(config, "dev_id", "7700")
    for user_id, name in (("7700", "dona"), ("7701", "sortuda"), ("7702", "comum")):
        UserModel.get_or_create(user_id, name=name)

    async def fetch_user_db(name):
        return UserModel.get_or_none("7701")

    monkeypatch.setattr(bot, "fetch_user_db", fetch_user_db)
    owner = dict(author="dona", author_id="7700", user=True)
    for amount, reply in (("50", "com 50 cookies"), ("1.000 parabéns", "com 1000 cookies"), ("", "com um cookie"), ("feliz ano novo", "com um cookie")):
        assert await run(bot, "give", "sortuda", amount=amount, **owner) == [f"você presenteou @sortuda {reply} 🎁"]
    for amount in ("0", "-5", "1000001", "99999999999999999999"):
        assert await run(bot, "give", "sortuda", amount=amount, **owner) == ["dá para dar de 1 a 1.000.000 cookies por vez"]
    lucky, dona = UserModel.get_or_none("7701"), UserModel.get_or_none("7700")
    assert lucky.cookies.stocked == lucky.cookies.received == 1052
    assert not dona.cookies or (dona.cookies.donated == 0 and dona.cookies.daily == 1)

    # quem não é o dono continua com um por dia, mesmo pedindo mais ou usando o nick do dono
    other = dict(author=config.dev, author_id="7702", user=True)
    assert await run(bot, "give", "sortuda", amount="50", **other) == ["você presenteou @sortuda com um cookie 🎁"]
    assert (await run(bot, "give", "sortuda", amount="50", **other))[0].startswith("você já usou seu cookie diário")

    bucket = bot.get_command("give")._buckets[0]
    ctx = lambda user_id: NS(author=NS(id=user_id, name="x"), chatter=NS(id=user_id), broadcaster=NS(id="1"))
    assert await bucket.get_cooldown(ctx("7700")) is None
    assert await bucket.get_cooldown(ctx("7702")) is not None
