# -*- coding: utf-8 -*-
from braybotinho.bot import BrayBotinho
import re

from braybotinho.ext.commands import Bucket, Cog, Context, cooldown, command, helper, usage

CLEAR_WORDS = ("remover", "limpar", "apagar", "nenhuma", "nenhum")
HEX_COLOR = re.compile(r"#?([0-9a-fA-F]{6})")


class Profile(Cog):
    """Perfil

    Comandos para salvar seus dados ou customizar seu perfil no bot
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot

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
