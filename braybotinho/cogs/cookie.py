# -*- coding: utf-8 -*-
import asyncio
from datetime import timedelta
from zoneinfo import ZoneInfo

from braybotinho import config
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Username, Bucket, Cog, Context, cooldown, command, examples, helper, usage
from braybotinho.ext.i18n import data_file, ordinal, tr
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
    return tr("você já usou seu cookie diário, a próxima fornada sai às {hour} (daqui {left}) ⌛", hour=hour, left=left)


OWNER_GIFT_MAX = 1_000_000  # por presente, só para um zero a mais não estragar o ranking


def is_owner(author) -> bool:
    """O dono do bot. Vale o ID da Twitch, que não muda com o nick; sem DEV_ID no .env, vale o nick."""
    return str(author.id) == str(config.dev_id) if config.dev_id else author.name == config.dev


def gift_bucket(ctx: Context):
    """Um %gift a cada 30 segundos por pessoa; o dono do bot não espera (None = sem limite)."""
    return None if is_owner(ctx.author) else Bucket.member(ctx)


def gift_amount(text: str) -> int:
    """Quantos cookies o dono quer dar: "50" ou "1.000". Sem número é 1; 0 se o número não valer."""
    word = (text.split() or [""])[0].replace(".", "")
    if not word.lstrip("-").isdecimal():
        return 1
    return int(word) if not word.startswith("-") and len(word) <= 7 and int(word) <= OWNER_GIFT_MAX else 0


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
            return await ctx.reply(tr("você não comeu nenhum cookie, uau!"))
        if amount < 0:
            return await ctx.reply(tr("para comer {amount} cookies, você antes precisa reverter a entropia", amount=amount))
        if amount > 1 and ctx.user.update_cookie(eat=amount):
            return await ctx.reply(tr("você comeu {amount} cookies de uma só vez 🥠", amount=amount))
        if amount > 1:
            return await ctx.reply(tr("você não tem {amount} cookies estocados para comer", amount=amount))
        if ctx.user.update_cookie(daily=True, eat=1) or ctx.user.update_cookie(eat=1):
            cookie = random_line_from_txt(data_file("cookies.txt"))
            return await ctx.reply(f"{cookie} 🥠")
        return await ctx.reply(daily_used_message())

    @helper("veja quantos cookies alguém já comeu")
    @usage("para usar: %cc <nome_do_usuario|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["cc", "cookies"])
    async def cookiecount(self, ctx: Context, name: Username = "") -> None:
        name = name or ctx.author.name
        if name == self.bot.nick:
            return await ctx.reply(tr("eu tenho cookies infinitos, e distribuo uma fração deles para vocês"))
        if name == ctx.author.name:
            user = ctx.user
        else:
            user = await self.bot.fetch_user_db(name)
            if not user:
                return await ctx.reply(tr("@{name} ainda não foi registrado (não usou nenhum comando)", name=name))
        if user.settings and not user.settings.mention:
            return await ctx.reply(tr("esse usuário optou por não permitir ser mencionado"))
        mention = tr("você") if name == ctx.author.name else f"@{name}"
        if user.cookies:
            return await ctx.reply(
                tr("{mention} já comeu {count} cookies, presenteou {donated}, foi presenteado com {received} e tem {stocked} estocados", mention=mention, count=user.cookies.count, donated=user.cookies.donated, received=user.cookies.received, stocked=user.cookies.stocked)
            )
        return await ctx.reply(tr("{mention} ainda não comeu nenhum cookie", mention=mention))

    @helper("presenteie alguém com seu cookie diário")
    @usage("para usar: %gift <nome_do_usuario>")
    @cooldown(rate=1, per=30, bucket=gift_bucket)
    @command(aliases=["give", "presente"])
    async def gift(self, ctx: Context, name: Username, *, amount: str = "") -> None:
        if name == self.bot.nick:
            return await ctx.reply(tr("eu não quero seu cookie"))
        if name == ctx.author.name:
            return await ctx.reply(tr("você presenteou você mesmo, uau!"))
        else:
            user_to = await self.bot.fetch_user_db(name)
            if not user_to:
                return await ctx.reply(tr("@{name} ainda não foi registrado (não usou nenhum comando)", name=name))
        if user_to.settings and not user_to.settings.mention:
            return await ctx.reply(tr("esse usuário optou por não permitir ser mencionado"))
        if is_owner(ctx.author):
            # não gasta o cookie diário nem o estoque, e não conta como doado para não distorcer o ranking de doadores
            total = gift_amount(amount)
            if not total:
                return await ctx.reply(tr("dá para dar de 1 a {max} cookies por vez", max=f"{OWNER_GIFT_MAX:,}".replace(",", ".")))
            user_to.update_cookie(receive=total)
            if total > 1:
                return await ctx.reply(tr("você presenteou @{name} com {total} cookies 🎁", name=name, total=total))
            return await ctx.reply(tr("você presenteou @{name} com um cookie 🎁", name=name))
        if ctx.user.update_cookie(daily=True, donate=1):
            user_to.update_cookie(receive=1)
            return await ctx.reply(tr("você presenteou @{name} com um cookie 🎁", name=name))
        return await ctx.reply(daily_used_message())

    @helper("aposte seu cookie diário para ter a chance de ganhar outros")
    @cooldown(rate=1, per=30, bucket=Bucket.member)
    @command(aliases=["sm"])
    async def slotmachine(self, ctx: Context) -> None:
        if ctx.user.update_cookie(daily=True):
            x, y, z = random_choices("🍇🍊🍋🍒🍉🍐", k=3)
            if x == y == z:
                ctx.user.update_cookie(earnings=10)
                return await ctx.reply(tr("[{x}{y}{z}] você usou seu cookie diário e ganhou 10 cookies! PogChamp", x=x, y=y, z=z))
            elif x == y or x == z or y == z:
                ctx.user.update_cookie(earnings=3)
                return await ctx.reply(tr("[{x}{y}{z}] você usou seu cookie diário e ganhou 3 cookies!", x=x, y=y, z=z))
            else:
                return await ctx.reply(tr("[{x}{y}{z}] você perdeu seu cookie diário...", x=x, y=y, z=z))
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
        estoque = tr(" Você tem {stocked} {cookies} no estoque.", stocked=stocked, cookies="cookie" if stocked == 1 else "cookies") if stocked else ""
        if available:
            return await ctx.reply(
                tr("seu cookie diário está fresquinho esperando você: use {prefix}cookie, {prefix}stock, {prefix}gift ou {prefix}sm. A fornada seguinte sai às {hour} 🥠{estoque}", prefix=ctx.prefix, hour=hour, left=left, estoque=estoque)
            )
        return await ctx.reply(tr("a próxima fornada sai às {hour} (daqui {left}) ⌛{estoque}", hour=hour, left=left, estoque=estoque))

    @helper("estoque o seu cookie diário para gastar depois: cookies são a moeda de vários comandos")
    @cooldown(rate=1, per=30, bucket=Bucket.member)
    @command()
    async def stock(self, ctx: Context) -> None:
        if ctx.user.update_cookie(daily=True):
            return await ctx.reply(tr("você estocou seu cookie diário"))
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
            "eaten": ("count", "maiores comedores de cookies", "comidos"),
            "given": ("donated", "maiores doadores de cookies", "doados"),
            "gifted": ("donated", "maiores doadores de cookies", "doados"),
            "recebidos": ("received", "quem mais ganhou cookies", "recebidos"),
            "received": ("received", "quem mais ganhou cookies", "recebidos"),
        }
        option = options.get(order_by.strip().lower())
        if not option:
            return await ctx.reply(tr("para usar: {prefix}top <comidos|doados|recebidos>", prefix=ctx.prefix))
        column, title, label = option
        top = await asyncio.to_thread(UserModel.top_cookies, 5, column)
        if not top:
            return await ctx.reply(tr("ainda não tem ninguém nesse ranking, use {prefix}cookie para começar", prefix=ctx.prefix))
        # sem "@" para não notificar todo mundo do ranking
        badges = await asyncio.to_thread(UserModel.badges, [name for name, _ in top])
        entries = " | ".join(
            f"{ordinal(i)} {with_badge(name, badges)} ({total} {tr(label)})" for i, (name, total) in enumerate(top, start=1)
        )
        path = "ranking/cookies" + ("" if label == "comidos" else f"?tipo={label}")
        return await ctx.reply(f"{tr(title)}: {entries} 🥠{ranking_link(path)}")


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Cookie(bot))
