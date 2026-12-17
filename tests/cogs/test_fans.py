from datetime import date, timedelta

import pytest

from braybotinho.ext.config import config
from braybotinho.ext.database import db
from braybotinho.ext.usage import CommandUsage, usage
from tests.conftest import run


@pytest.fixture(autouse=True)
def clean():
    usage.flush()
    db.execute("DELETE FROM fan_uses")
    yield
    usage.flush()
    db.execute("DELETE FROM fan_uses")


@pytest.fixture
def here(bot):
    from braybotinho.models.channel import ChannelModel

    bot.channels["fasland"] = ChannelModel(id="555", name="fasland")
    yield bot.channels["fasland"]
    bot.channels.pop("fasland", None)


def here_channel(bot):
    return bot.channels["fasland"]


def uses(channel, user_id, name, times, day=None):
    for _ in range(times):
        usage.record_fan(channel, user_id, name)
    usage.flush()
    if day:
        db.execute("UPDATE fan_uses SET day = ? WHERE user_id = ? AND day = ?", (day, user_id, CommandUsage.today()))


async def test_top_fans_sums_every_channel_and_leaves_out_the_bot(bot):
    uses("c1", "11", "ana", 3)
    uses("c2", "11", "ana", 4)
    uses("c1", "12", "bia", 5)
    uses("c1", config.bot_id, "braybotinho", 50)
    replies = await run(bot, "fas")
    assert replies == ["fãs do BrayBotinho (comandos usados): 1º ana (7) | 2º bia (5) 🤖"]


async def test_top_fans_of_this_channel_and_of_the_week(bot, here):
    channel = here_channel(bot)
    old = (date.fromisoformat(CommandUsage.today()) - timedelta(days=10)).isoformat()
    uses(channel.id, "11", "ana", 2)
    uses("outro", "12", "bia", 9)
    uses(channel.id, "13", "caio", 20, day=old)
    here = await run(bot, "fas", channel=channel.name, args="canal")
    assert here == [f"fãs do BrayBotinho neste canal (comandos usados): 1º caio (20) | 2º ana (2) 🤖"]
    week = await run(bot, "fas", args="semana")
    assert week == ["fãs do BrayBotinho nos últimos 7 dias (comandos usados): 1º bia (9) | 2º ana (2) 🤖"]


async def test_position_of_one_person(bot):
    uses("c1", "11", "ana", 3)
    uses("c1", "12", "Bia", 5)
    assert await run(bot, "fas", args="@bia") == ["bia está em 1º entre 2 fãs do BrayBotinho, com 5 comandos usados"]
    assert await run(bot, "fas", args="ana") == ["ana está em 2º entre 2 fãs do BrayBotinho, com 3 comandos usados"]
    assert await run(bot, "fas", args="zé") == ["zé ainda não usou nenhum comando do bot"]


async def test_empty_ranking(bot):
    assert await run(bot, "fas") == ["ninguém usou comandos do bot ainda"]


async def test_using_a_command_counts_for_the_ranking(bot, here):
    channel = here_channel(bot)
    from tests.conftest import Ctx

    ctx = Ctx(bot, author="dani", author_id="77", channel=channel.name, invoked_with="ping")
    ctx.command = bot.get_command("ping")
    bot.record_use(ctx)
    assert await run(bot, "fas") == ["fãs do BrayBotinho (comandos usados): 1º dani (1) 🤖"]
