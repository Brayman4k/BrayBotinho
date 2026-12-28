# -*- coding: utf-8 -*-
import asyncio
import re
from datetime import timedelta

from braybotinho import logger
from braybotinho.bot import BrayBotinho

from braybotinho.ext.commands import Bucket, Cog, Context, Username, cooldown, command, examples, helper, routine, usage
from braybotinho.ext.config import config
from braybotinho.ext.database import db
from braybotinho.ext.usage import usage as counter
from braybotinho.models import achievements, profile, profile_history
from braybotinho.models.user import UserModel

CLEAR_WORDS = ("remover", "limpar", "apagar", "nenhuma", "nenhum")
PRIVATE_WORDS = ("privar", "privado", "privada", "fechar", "esconder")
PUBLIC_WORDS = ("abrir", "aberto", "publico", "público", "mostrar")
HEX_COLOR = re.compile(r"#?([0-9a-fA-F]{6})")


class Profile(Cog):
    """Perfil

    Comandos para salvar seus dados ou customizar seu perfil no bot
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot

    async def component_load(self) -> None:
        self.routine_history.start()

    async def component_teardown(self) -> None:
        self.routine_history.cancel()

    @routine(delta=timedelta(minutes=10), wait_first=True)
    async def routine_history(self) -> None:
        try:
            await asyncio.to_thread(self.save_history)
        except Exception as error:  # uma falha não pode parar a rotina
            logger.error(f"perfil: histórico falhou ({type(error).__name__}: {error})")

    @staticmethod
    def save_history() -> None:
        """Guarda a aura e o XP do dia (para o gráfico) e as conquistas de quem usou o bot hoje."""
        day = counter.today()
        profile_history.snapshot(day)
        for row in db.fetchall("SELECT DISTINCT user_id FROM fan_uses WHERE day = ? AND user_id NOT LIKE 'kick:%'", (day,)):
            user = UserModel.get_or_none(row["user_id"])
            if user:
                achievements.sync(user)

    @helper("veja o seu perfil no site (ou o de alguém), com tudo o que você já juntou no bot, e escolha se ele fica privado")
    @usage("para usar: %perfil <nome_do_usuario|privar|abrir>")
    @examples(
        ("%perfil", "o link do seu perfil no site"),
        ("%perfil fulano", "o link do perfil do fulano"),
        ("%perfil privar", "só você vê o seu perfil, entrando no site"),
        ("%perfil abrir", "todo mundo pode ver o seu perfil"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["profile"])
    async def perfil(self, ctx: Context, name: Username = "") -> None:
        site = config.site_url.rstrip("/")
        if not site:
            return await ctx.reply("os perfis ficam no site do bot, que não está ligado agora")
        user_id = str(ctx.author.id)
        if name in PRIVATE_WORDS:
            await asyncio.to_thread(profile.set_private, user_id, True)
            return await ctx.reply(f"seu perfil agora é privado, só você consegue ver 🔒 (para abrir: {ctx.prefix}perfil abrir)")
        if name in PUBLIC_WORDS:
            await asyncio.to_thread(profile.set_private, user_id, False)
            return await ctx.reply(f"seu perfil agora é público: {site}/perfil/{ctx.author.name}")
        if not name or name == ctx.author.name:
            if await asyncio.to_thread(profile.is_private, user_id):
                return await ctx.reply(f"seu perfil é privado 🔒 entre no site para ver: {site}/perfil/{ctx.author.name} (para abrir: {ctx.prefix}perfil abrir)")
            return await ctx.reply(f"seu perfil: {site}/perfil/{ctx.author.name} (para deixar privado: {ctx.prefix}perfil privar)")
        if name == self.bot.nick:
            return await ctx.reply("meu perfil é o próprio site: " + site)
        found = await asyncio.to_thread(profile.find, name)
        if not found:
            return await ctx.reply(f"@{name} ainda não tem perfil (não usou nenhum comando)")
        if await asyncio.to_thread(profile.is_private, found[0]):
            return await ctx.reply("esse perfil é privado 🔒")
        return await ctx.reply(f"perfil de {name}: {site}/perfil/{name}")

    @helper("defina sua badge de apoiador")
    @usage("digite o comando e um emoji que quiser usar como badge")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["setbadge"])
    async def savebadge(self, ctx: Context, *, emoji: str = "") -> None:
        emoji = emoji.strip()
        if emoji.lower() in CLEAR_WORDS:
            ctx.user.update_settings(clear="badge")
            return await ctx.reply("sua badge foi removida")
        if not emoji:
            badge = ctx.user.settings.badge if ctx.user.settings else None
            if badge:
                return await ctx.reply(f"sua badge é {badge} (para remover: {ctx.prefix}setbadge remover)")
            return await ctx.reply(f"para usar: {ctx.prefix}setbadge <emoji>")
        if " " in emoji or len(emoji) > 12 or emoji.isascii():
            return await ctx.reply("a badge precisa ser um único emoji")
        ctx.user.update_settings(badge=emoji)
        return await ctx.reply(f"sua badge agora é {emoji}")

    @helper("salve sua cidade: o %wt, o %previsao e o %hora passam a funcionar sem digitar nada")
    @usage("digite o comando e o nome da sua cidade para agilizar a previsão do tempo")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["setcity"])
    async def savecity(self, ctx: Context, *, content: str = "") -> None:
        content = " ".join(content.split())
        if content.lower() in CLEAR_WORDS:
            ctx.user.update_settings(clear="city")
            return await ctx.reply("sua cidade foi removida")
        if not content:
            city = ctx.user.settings.city if ctx.user.settings else None
            if city:
                return await ctx.reply(f"sua cidade salva é {city} (para remover: {ctx.prefix}setcity remover)")
            return await ctx.reply(f"para usar: {ctx.prefix}setcity <cidade>")
        if len(content) > 60:
            return await ctx.reply("esse nome de cidade é muito comprido")
        ctx.user.update_settings(city=content)
        return await ctx.reply(f"cidade salva: {content}, agora é só usar {ctx.prefix}wt sem nada para ver a previsão 🌤")

    @helper("salve um código hexadecimal de cor")
    @usage("digite o comando e um código de cor hexadecimal (ex: #FF0000)")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["setcolor"])
    async def savecolor(self, ctx: Context, *, content: str = "") -> None:
        content = content.strip()
        if content.lower() in CLEAR_WORDS:
            ctx.user.update_settings(clear="colors")
            return await ctx.reply("suas cores salvas foram apagadas")
        match = HEX_COLOR.fullmatch(content)
        if not match:
            return await ctx.reply(f"para usar: {ctx.prefix}setcolor <código hexadecimal, ex: #FF0000>")
        color = "#" + match.group(1).upper()
        colors = ctx.user.settings.colors if ctx.user.settings else []
        if color in (colors or []):
            return await ctx.reply(f"você já salvou a cor {color}")
        if not ctx.user.update_settings(color=color):
            return await ctx.reply(f"você já salvou 10 cores, apague com {ctx.prefix}setcolor limpar")
        return await ctx.reply(f"cor {color} salva, veja suas cores com {ctx.prefix}color")

    @helper("permita que utilizem comandos direcionados a você novamente")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command()
    async def mention(self, ctx: Context) -> None:
        ctx.user.update_settings(mention=True)
        return await ctx.reply(f"agora será possível usar comandos direcionados a você novamente")

    @helper("impeça que utilizem comandos direcionados a você")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command()
    async def unmention(self, ctx: Context) -> None:
        ctx.user.update_settings(mention=False)
        return await ctx.reply(f"não será mais possível usar comandos direcionados a você")


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Profile(bot))
