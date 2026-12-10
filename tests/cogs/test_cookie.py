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
