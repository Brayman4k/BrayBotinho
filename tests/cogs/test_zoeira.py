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


@pytest.mark.parametrize("name", [c for c in COMMANDS if c not in ("roast", "aura", "redflag")])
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


async def test_redflag_changes_every_time_without_quick_repeats(bot, nobody_on_twitch):
    zoeira = module(bot)
    assert len(zoeira["RED_FLAGS"]) >= 80 and len(set(zoeira["RED_FLAGS"])) == len(zoeira["RED_FLAGS"])
    assert not any("bicicleta" in f for f in zoeira["RED_FLAGS"])
    replies = [(await run(bot, "redflag", name="ana"))[0] for _ in range(40)]
    assert len(set(replies)) == 40
    assert all(r.startswith("a red flag de @ana: ") and r.endswith(" 🚩") for r in replies)
    mine = (await run(bot, "redflag", author="fulano"))[0]
    assert mine.startswith("sua red flag: ")


async def test_aura_adds_once_a_day_and_keeps_a_balance(bot, monkeypatch):
    from types import SimpleNamespace as NS

    async def fetch_user(name=None, id=None):
        return NS(id=900, name=name)

    monkeypatch.setattr(bot, "fetch_user", fetch_user)
    zoeira = module(bot)
    monkeypatch.setitem(zoeira, "next_batch", lambda: ("21h", "2h15min"))
    monkeypatch.setitem(zoeira, "aura_points", lambda name: {"2026-12-01": 500, "2026-12-02": -200}[zoeira["aura_day"]()])
    monkeypatch.setitem(zoeira, "aura_day", lambda: "2026-12-01")
    first = (await run(bot, "aura", name="ana"))[0]
    assert first.startswith("@ana ganhou +500 de aura hoje") and first.endswith("saldo: +500 de aura")
    assert (await run(bot, "aura", name="ana"))[0] == "@ana já farmou +500 de aura hoje, a próxima sai às 21h (daqui 2h15min) ⌛ | saldo: +500 de aura"
    monkeypatch.setitem(zoeira, "aura_day", lambda: "2026-12-02")
    second = (await run(bot, "aura", name="ana"))[0]
    assert second.startswith("@ana perdeu 200 de aura hoje") and second.endswith("saldo: +300 de aura")
    assert (await run(bot, "aura", name="ana"))[0] == "@ana já perdeu 200 de aura hoje, a próxima sai às 21h (daqui 2h15min) ⌛ | saldo: +300 de aura"
    reply = (await run(bot, "rankaura", channel="canal"))[0]
    assert reply.startswith("mais aura do canal: 1º ") and "º ana +300" in reply
    assert "º ana +300" in (await run(bot, "rankaura", order="geral", channel="outro"))[0]
    assert (await run(bot, "rankaura", channel="outro"))[0] == "ninguém deste canal farmou aura ainda, use %aura"


def test_aura_day_changes_at_21h_like_the_cookie(bot, monkeypatch):
    from datetime import datetime

    zoeira = module(bot)
    days, points = [], []
    for now in (datetime(2026, 12, 30, 2, 0), datetime(2026, 12, 30, 23, 59), datetime(2026, 12, 31, 0, 0)):  # UTC
        monkeypatch.setitem(zoeira, "utcnow", lambda now=now: now)
        days.append(zoeira["aura_day"]())
        points.append([zoeira["aura_points"](f"pessoa{i}") for i in range(10)])
    assert days == ["2026-12-30", "2026-12-30", "2026-12-31"]  # 23h, 20h59 e 21h de Brasília
    assert points[0] == points[1] != points[2]
