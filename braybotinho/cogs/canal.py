# -*- coding: utf-8 -*-
"""Rankings que dependem da autorização do streamer no painel do site (login com a Twitch):
quem mais deu bits no canal e quem mais presenteou subs. Sem autorização, o bot explica como liberar."""
import time
from collections import Counter
from datetime import datetime, timezone

import twitchio

from braybotinho import config, logger
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Bucket, Cog, Context, cooldown, command, examples, helper, usage

# o que o painel pede ao streamer, além de saber quem ele é
PAINEL_SCOPES = ("bits:read", "channel:read:subscriptions")

# palavra no chat -> período da Twitch
BITS_PERIODS = {
    "hoje": "day", "dia": "day",
    "semana": "week",
    "mes": "month", "mês": "month",
    "ano": "year",
    "geral": "all", "sempre": "all", "total": "all",
}
BITS_PERIOD_NAMES = {"day": "de hoje", "week": "da semana", "month": "do mês", "year": "do ano", "all": "de todos os tempos"}
GIFTS_CACHE_SECONDS = 10 * 60
ANONYMOUS_GIFTER = "ananonymousgifter"


class NotAuthorized(Exception):
    """O streamer ainda não entrou no painel, ou não deu a permissão que falta."""


def painel_url() -> str:
    return f"{config.site_url.rstrip('/')}/painel" if config.site_url else "o painel do site"


def has_token(bot: BrayBotinho, channel_id: str) -> bool:
    return str(channel_id) in bot.tokens


async def top_bits(bot: BrayBotinho, channel_id: str, period: str = "all", count: int = 100) -> list[tuple[str, int]]:
    """Quem mais deu bits no canal no período: [(nome, bits)], do maior para o menor."""
    if not has_token(bot, channel_id):
        raise NotAuthorized
    started_at = None if period == "all" else datetime.now(timezone.utc)
    user = bot.create_partialuser(user_id=str(channel_id))
    try:
        board = await user.fetch_bits_leaderboard(count=count, period=period, started_at=started_at)
    except twitchio.HTTPException as error:
        if error.status in (401, 403):
            raise NotAuthorized from error
        raise
    return [(leader.user.display_name or leader.user.name, leader.score) for leader in board.leaders]


_gifts_cache: dict[str, tuple[float, list[tuple[str, int]], int]] = {}


async def top_gifters(bot: BrayBotinho, channel_id: str) -> tuple[list[tuple[str, int]], int]:
    """Quem presenteou os subs que estão ativos agora: ([(nome, subs)], total de subs de presente ativos).

    A Twitch não mostra o histórico de presentes, só as assinaturas ativas e quem as deu."""
    channel_id = str(channel_id)
    cached = _gifts_cache.get(channel_id)
    if cached and time.monotonic() - cached[0] < GIFTS_CACHE_SECONDS:
        return cached[1], cached[2]
    if not has_token(bot, channel_id):
        raise NotAuthorized
    user = bot.create_partialuser(user_id=channel_id)
    counts: Counter = Counter()
    names: dict[str, str] = {}
    try:
        subscriptions = await user.fetch_broadcaster_subscriptions(first=100)
        async for sub in subscriptions.subscriptions:
            if not sub.gift or not sub.gifter or (sub.gifter.name or "").lower() == ANONYMOUS_GIFTER:
                continue
            key = (sub.gifter.name or "").lower()
            counts[key] += 1
            names[key] = sub.gifter.display_name or sub.gifter.name
    except twitchio.HTTPException as error:
        if error.status in (401, 403):
            raise NotAuthorized from error
        raise
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    result = [(names[key], n) for key, n in ranked]
    total = sum(counts.values())
    _gifts_cache[channel_id] = (time.monotonic(), result, total)
    return result, total


class Canal(Cog):
    """Canal

    Rankings de bits e de subs de presente do canal (o streamer libera no painel do site)
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot

    async def not_authorized(self, ctx: Context) -> None:
        await ctx.reply(
            f"o streamer ainda não liberou esse ranking: é só entrar em {painel_url()} com a conta da Twitch "
            "(não precisa disso para usar o bot, só libera essas listas)"
        )

    @helper("veja quem mais deu bits no canal (hoje, na semana, no mês, no ano ou desde sempre)")
    @usage("para usar: %topbits <hoje|semana|mes|ano|geral>")
    @examples(("%topbits", "desde sempre"), ("%topbits mes", "neste mês"))
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["rankbits", "topcheers", "topcheer", "maisbits"])
    async def topbits(self, ctx: Context, *, option: str = "") -> None:
        word = option.strip().lower()
        period = BITS_PERIODS.get(word or "geral")
        if not period:
            return await ctx.reply(f"para usar: {ctx.prefix}topbits <hoje|semana|mes|ano|geral>")
        try:
            leaders = await top_bits(self.bot, ctx.channel.id, period, count=5)
        except NotAuthorized:
            return await self.not_authorized(ctx)
        except Exception as error:
            logger.error(f"%topbits em {ctx.channel.name}: {error}")
            return await ctx.reply("a Twitch não respondeu agora, tente de novo daqui a pouco")
        title = f"quem mais deu bits {BITS_PERIOD_NAMES[period]}"
        if not leaders:
            return await ctx.reply(f"{title}: ninguém ainda 💎")
        # sem "@" para não notificar ninguém
        entries = " | ".join(f"{i}º {name} {bits:,}".replace(",", ".") for i, (name, bits) in enumerate(leaders, start=1))
        return await ctx.reply(f"{title}: {entries} 💎")

    @helper("veja quem presenteou mais subs que estão ativos no canal")
    @usage("para usar: %topsubgifts")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["topgifts", "topgift", "topsubgift", "rankgifts", "topsubs", "maissubs"])
    async def topsubgifts(self, ctx: Context) -> None:
        try:
            gifters, total = await top_gifters(self.bot, ctx.channel.id)
        except NotAuthorized:
            return await self.not_authorized(ctx)
        except Exception as error:
            logger.error(f"%topsubgifts em {ctx.channel.name}: {error}")
            return await ctx.reply("a Twitch não respondeu agora, tente de novo daqui a pouco")
        if not gifters:
            return await ctx.reply("nenhum sub de presente ativo no canal agora 🎁")
        entries = " | ".join(f"{i}º {name} {n}" for i, (name, n) in enumerate(gifters[:5], start=1))
        return await ctx.reply(f"quem mais presenteou os {total} subs de presente ativos: {entries} 🎁")


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Canal(bot))
