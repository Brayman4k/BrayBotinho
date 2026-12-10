# -*- coding: utf-8 -*-
import pytest

from tests.conftest import run

COMMANDS = ["larp", "roast", "aura", "delulu", "redflag", "sigma"]


@pytest.fixture
def nobody_on_twitch(bot, monkeypatch):
    async def fetch_user(name=None, id=None):
        return None

    monkeypatch.setattr(bot, "fetch_user", fetch_user)


def module(bot):
    return bot.get_command("larp")._callback.__globals__


@pytest.mark.parametrize("name", [c for c in COMMANDS if c != "roast"])
async def test_fixed_during_the_day_and_changes_between_days(bot, monkeypatch, nobody_on_twitch, name):
    zoeira = module(bot)
    answers = set()
    for day in range(1, 15):
        date = f"2026-12-{day:02d}"
        monkeypatch.setitem(zoeira, "today", lambda date=date: date)
        monkeypatch.setitem(zoeira["daily_percentage"].__globals__, "today", lambda date=date: date)
        first = await run(bot, name, name="ana")
        assert first == await run(bot, name, name="ana")
        assert "@ana" in first[0]
        answers.add(first[0])
    assert len(answers) > 3


@pytest.mark.parametrize("name", COMMANDS)
async def test_about_yourself_and_about_the_bot(bot, nobody_on_twitch, name):
    mine = (await run(bot, name, author="fulano"))[0]
    assert "@fulano" not in mine
    assert "🤖" in (await run(bot, name, name="braybotinho"))[0]


async def test_delulu_goes_from_1_to_100(bot, monkeypatch, nobody_on_twitch):
    seen = set()
    for n in range(300):
        reply = (await run(bot, "delulu", name=f"pessoa{n}"))[0]
        seen.add(int(reply.split(" está ")[1].split("%")[0]))
    assert min(seen) >= 1 and max(seen) <= 100


async def test_respects_unmention(bot, monkeypatch):
    from types import SimpleNamespace as NS

    async def fetch_user_db(name=None, id=None):
        return NS(settings=NS(mention=False))

    monkeypatch.setattr(bot, "fetch_user_db", fetch_user_db)
    for name in COMMANDS:
        assert await run(bot, name, name="tímido") == ["esse usuário optou por não permitir ser mencionado"]


async def test_roast_changes_every_time_without_quick_repeats(bot, nobody_on_twitch):
    replies = [(await run(bot, "roast", name="ana"))[0] for _ in range(40)]
    assert len(set(replies)) == 40
    assert all(r.startswith("@ana, ") for r in replies)
