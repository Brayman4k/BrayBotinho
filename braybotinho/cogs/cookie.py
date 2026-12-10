# -*- coding: utf-8 -*-
import asyncio
from datetime import timedelta
from zoneinfo import ZoneInfo

from braybotinho import config
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Username, Bucket, Cog, Context, cooldown, command, examples, helper, usage
from braybotinho.cogs.interact import ranking_link, with_badge
from braybotinho.models.mixins import utcnow
from braybotinho.models.user import UserModel
from braybotinho.utils.rand import random_line_from_txt, random_choices


def next_batch() -> tuple[str, str]:
    """A próxima fornada (o cookie diário volta à meia-noite UTC): a hora local e quanto falta, ex. ("21h", "2h15min")."""
    now = utcnow()
    batch = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    local = batch.replace(tzinfo=ZoneInfo("UTC")).astimezone(ZoneInfo(config.timezone))
    minutes = max(1, -(-int((batch - now).total_seconds()) // 60))  # arredonda para cima
    hours, minutes = divmod(minutes, 60)
    left = (f"{hours}h" if hours else "") + (f"{minutes:02d}min" if hours and minutes else f"{minutes}min" if minutes else "")
    return local.strftime("%Hh%M" if local.minute else "%Hh"), left


def daily_used_message() -> str:
    hour, left = next_batch()
    return f"você já usou seu cookie diário, a próxima fornada sai às {hour} (daqui {left}) ⌛"


class Cookie(Cog):
    """Cookie

    Todos os usuários ganham 1 cookie por dia, e existem diversas formas de gastá-lo"""

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot

    @helper("coma um cookie e receba uma frase da sorte")
    @usage("para usar: %cookie <quantidade|1>")
    @cooldown(rate=1, per=30, bucket=Bucket.member)
    @command()
    async def cookie(self, ctx: Context, amount: int = 1) -> None:
        if amount == 0:
            return await ctx.reply("você não comeu nenhum cookie, uau!")
        if amount < 0:
            return await ctx.reply(f"para comer {amount} cookies, você antes precisa reverter a entropia")
        if amount > 1 and ctx.user.update_cookie(eat=amount):
            return await ctx.reply(f"você comeu {amount} cookies de uma só vez 🥠")
        if amount > 1:
            return await ctx.reply(f"você não tem {amount} cookies estocados para comer")
        if ctx.user.update_cookie(daily=True, eat=1) or ctx.user.update_cookie(eat=1):
            cookie = random_line_from_txt("braybotinho//data//cookies.txt")
            return await ctx.reply(f"{cookie} 🥠")
        return await ctx.reply(daily_used_message())

    @helper("veja quantos cookies alguém já comeu")
    @usage("para usar: %cc <nome_do_usuario|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["cc", "cookies"])
    async def cookiecount(self, ctx: Context, name: Username = "") -> None:
        name = name or ctx.author.name
        if name == self.bot.nick:
            return await ctx.reply("eu tenho cookies infinitos, e distribuo uma fração deles para vocês")
        if name == ctx.author.name:
            user = ctx.user
        else:
            user = await self.bot.fetch_user_db(name)
            if not user:
                return await ctx.reply(f"@{name} ainda não foi registrado (não usou nenhum comando)")
        if user.settings and not user.settings.mention:
            return await ctx.reply("esse usuário optou por não permitir ser mencionado")
        mention = "você" if name == ctx.author.name else f"@{name}"
        if user.cookies:
            return await ctx.reply(
                f"{mention} já comeu {user.cookies.count} cookies, presenteou {user.cookies.donated}, "
                f"foi presenteado com {user.cookies.received} e tem {user.cookies.stocked} estocados"
            )
        return await ctx.reply(f"{mention} ainda não comeu nenhum cookie")

    @helper("presenteie alguém com seu cookie diário")
    @usage("para usar: %gift <nome_do_usuario>")
    @cooldown(rate=1, per=30, bucket=Bucket.member)
    @command(aliases=["give", "presente"])
    async def gift(self, ctx: Context, name: Username) -> None:
        if name == self.bot.nick:
            return await ctx.reply("eu não quero seu cookie")
        if name == ctx.author.name:
            return await ctx.reply("você presenteou você mesmo, uau!")
        else:
            user_to = await self.bot.fetch_user_db(name)
            if not user_to:
                return await ctx.reply(f"@{name} ainda não foi registrado (não usou nenhum comando)")
        if user_to.settings and not user_to.settings.mention:
            return await ctx.reply("esse usuário optou por não permitir ser mencionado")
        if ctx.user.update_cookie(daily=True, donate=1):
            user_to.update_cookie(receive=1)
            return await ctx.reply(f"você presenteou @{name} com um cookie 🎁")
        return await ctx.reply(daily_used_message())

    @helper("aposte seu cookie diário para ter a chance de ganhar outros")
    @cooldown(rate=1, per=30, bucket=Bucket.member)
    @command(aliases=["sm"])
    async def slotmachine(self, ctx: Context) -> None:
        if ctx.user.update_cookie(daily=True):
            x, y, z = random_choices("🍇🍊🍋🍒🍉🍐", k=3)
            if x == y == z:
                ctx.user.update_cookie(earnings=10)
                return await ctx.reply(f"[{x}{y}{z}] você usou seu cookie diário e ganhou 10 cookies! PogChamp")
            elif x == y or x == z or y == z:
                ctx.user.update_cookie(earnings=3)
                return await ctx.reply(f"[{x}{y}{z}] você usou seu cookie diário e ganhou 3 cookies!")
            else:
                return await ctx.reply(f"[{x}{y}{z}] você perdeu seu cookie diário...")
        return await ctx.reply(daily_used_message())

    @helper("veja se o seu cookie diário de hoje está disponível e quando sai a próxima fornada")
    @cooldown(rate=2, per=10, bucket=Bucket.member)
    @command(aliases=["proximocookie", "próximocookie", "proximafornada", "próximafornada"])
    async def fornada(self, ctx: Context) -> None:
        hour, left = next_batch()
        cookies = ctx.user.cookies
        today = utcnow().date()
        available = not cookies or cookies.daily > 0 or cookies.updated_on.date() != today
        stocked = cookies.stocked if cookies else 0
        estoque = f" Você tem {stocked} {'cookie' if stocked == 1 else 'cookies'} no estoque." if stocked else ""
        if available:
            return await ctx.reply(
                f"seu cookie diário está fresquinho esperando você: use {ctx.prefix}cookie, {ctx.prefix}stock, "
                f"{ctx.prefix}gift ou {ctx.prefix}sm. A fornada seguinte sai às {hour} 🥠{estoque}"
            )
        return await ctx.reply(f"a próxima fornada sai às {hour} (daqui {left}) ⌛{estoque}")

    @helper("estoque o seu cookie diário para gastar depois: cookies são a moeda de vários comandos")
    @cooldown(rate=1, per=30, bucket=Bucket.member)
    @command()
    async def stock(self, ctx: Context) -> None:
        if ctx.user.update_cookie(daily=True):
            return await ctx.reply("você estocou seu cookie diário")
        return await ctx.reply(daily_used_message())

    @helper("veja quais são os maiores comedores ou doadores de cookies")
    @usage("para usar: %top <comidos|doados|recebidos>")
    @examples(
        ("%top", "quem mais comeu cookies"),
        ("%top doados", "quem mais deu cookies de presente"),
        ("%top recebidos", "quem mais ganhou cookies"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["topcookie", "topcookies"])
    async def top(self, ctx: Context, order_by: str = "") -> None:
        options = {
            "": ("count", "maiores comedores de cookies", "comidos"),
            "comidos": ("count", "maiores comedores de cookies", "comidos"),
            "count": ("count", "maiores comedores de cookies", "comidos"),
            "doados": ("donated", "maiores doadores de cookies", "doados"),
            "doadores": ("donated", "maiores doadores de cookies", "doados"),
            "donated": ("donated", "maiores doadores de cookies", "doados"),
            "recebidos": ("received", "quem mais ganhou cookies", "recebidos"),
            "received": ("received", "quem mais ganhou cookies", "recebidos"),
        }
        option = options.get(order_by.strip().lower())
        if not option:
            return await ctx.reply(f"para usar: {ctx.prefix}top <comidos|doados|recebidos>")
        column, title, label = option
        top = await asyncio.to_thread(UserModel.top_cookies, 5, column)
        if not top:
            return await ctx.reply(f"ainda não tem ninguém nesse ranking, use {ctx.prefix}cookie para começar")
        # sem "@" para não notificar todo mundo do ranking
        badges = await asyncio.to_thread(UserModel.badges, [name for name, _ in top])
        entries = " | ".join(
            f"{i}º {with_badge(name, badges)} ({total} {label})" for i, (name, total) in enumerate(top, start=1)
        )
        path = "ranking/cookies" + ("" if label == "comidos" else f"?tipo={label}")
        return await ctx.reply(f"{title}: {entries} 🥠{ranking_link(path)}")


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Cookie(bot))
