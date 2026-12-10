# -*- coding: utf-8 -*-
import pytest

from tests.conftest import run


@pytest.mark.parametrize("command, expected", [
    ("hug", "você abraçou @ciclano 🤗"),
    ("kiss", "você deu um beijinho em @ciclano 😚"),
    ("pat", "você fez cafuné em @ciclano 😊"),
    ("slap", "você deu um tapa em @ciclano 👋"),
    ("tuck", "você colocou @ciclano na cama 🙂👉🛏"),
])
async def test_interactions(bot, command, expected):
    assert await run(bot, command, "ciclano") == [expected]


async def test_hug_yourself_and_the_bot(bot):
    assert await run(bot, "hug", "fulano", author="fulano") == ["você tentou se abraçar..."]
    assert await run(bot, "hug", "braybotinho") == ["🤗"]


@pytest.mark.parametrize("alias, command", [
    ("abraco", "hug"), ("beijo", "kiss"), ("tapa", "slap"), ("cafune", "pat"), ("amor", "love"),
    ("odio", "hate"), ("toba", "boga"), ("forca", "hangman"), ("clima", "weather"), ("ajuda", "help"),
])
async def test_portuguese_aliases(bot, alias, command):
    assert bot.get_command(alias).name == command


def cog_module(bot, command):
    """O módulo da forma como o bot carregou (o carregador do TwitchIO cria a sua própria cópia)."""
    return bot.get_command(command)._callback.__globals__


async def test_hate_is_fixed_during_the_day_and_ignores_order(bot, monkeypatch):
    interact = cog_module(bot, "hate")

    monkeypatch.setitem(interact, "today", lambda: "2026-12-10")
    first = await run(bot, "hate", "ana", "bia")
    assert first == await run(bot, "hate", "ana", "bia")
    assert first[0].split(":")[1] == (await run(bot, "hate", "bia", "ana"))[0].split(":")[1]
    days = set()
    for day in range(1, 15):
        monkeypatch.setitem(interact, "today", lambda day=day: f"2026-12-{day:02d}")
        days.add((await run(bot, "hate", "ana", "bia"))[0])
    assert len(days) > 1  # muda de um dia para o outro


async def test_hate_special_cases(bot):
    assert await run(bot, "hate", "fulano", author="fulano") == ["ninguém consegue se odiar tanto assim... né?"]
    assert await run(bot, "hate", "braybotinho") == ["eu não odeio ninguém, sou só um bot 🤖"]


async def test_love_is_fixed_during_the_day(bot, monkeypatch):
    interact = cog_module(bot, "love")

    monkeypatch.setitem(interact, "today", lambda: "2026-12-10")
    assert await run(bot, "love", "ana", "bia") == await run(bot, "love", "ana", "bia")


def test_daily_percentage_range(monkeypatch):
    from braybotinho.cogs import interact

    values = []
    for day in range(200):
        monkeypatch.setattr(interact, "today", lambda day=day: f"dia{day}")
        values.append(interact.daily_percentage("love:x"))
    assert min(values) >= 0 and max(values) <= 100
    assert len(set(values)) > 50


async def test_rankings_are_per_channel_with_global_option(bot):
    await run(bot, "penis", author="rank_a", author_id="r1", channel="canal1", user=True)
    await run(bot, "penis", author="rank_b", author_id="r2", channel="canal2", user=True)
    channel1 = (await run(bot, "rankpenis", channel="canal1"))[0]
    assert "rank_a" in channel1 and "rank_b" not in channel1
    overall = (await run(bot, "rankpenis", order="geral", channel="canal1"))[0]
    assert "rank_a" in overall and "rank_b" in overall


async def test_rankings_link_to_the_site(bot, monkeypatch):
    from braybotinho import config

    monkeypatch.setattr(config, "site_url", "https://braybotinho.com.br")
    for i in range(6):
        await run(bot, "penis", author=f"link_{i}", author_id=f"l{i}", channel="canal9", user=True)
    reply = (await run(bot, "rankpenis", order="menores", channel="canal9"))[0]
    assert reply.count("º ") == 5  # top 5 no chat, mesmo com o site
    assert reply.endswith("ranking completo: https://braybotinho.com.br/ranking/penis?canal=canal9&ordem=menores")
    top = (await run(bot, "top", order_by="doados"))[0]
    assert top.endswith("https://braybotinho.com.br/ranking/cookies?tipo=doados") or "ainda não tem ninguém" in top


async def test_help_lists_the_new_categories(bot):
    futebol = (await run(bot, "help", content="futebol"))[0]
    assert "%brasileirao" in futebol and "%time" in futebol
    curiosidades = (await run(bot, "help", content="curiosidades"))[0]
    assert "%curiosidade" in curiosidades and "%wiki" in curiosidades and "%lua" in curiosidades


@pytest.mark.parametrize("content, options", [
    ("pizza, hambúrguer, sushi", {"pizza", "hambúrguer", "sushi"}),
    ("pizza,hambúrguer,sushi", {"pizza", "hambúrguer", "sushi"}),
    ("pizza, açaí com granola ou sushi?", {"pizza", "açaí com granola", "sushi"}),
    ("sim ou não", {"sim", "não"}),
    ("cara coroa", {"cara", "coroa"}),
])
async def test_choice_splits_by_comma_and_ou(bot, content, options):
    seen = {(await run(bot, "choice", content=content))[0].removeprefix("eu escolhi: ") for _ in range(40)}
    assert seen == options
