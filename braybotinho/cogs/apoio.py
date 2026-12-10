# -*- coding: utf-8 -*-
from braybotinho import config
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Cog, Context, command, helper, usage
from braybotinho.models import support


class Apoio(Cog):
    """_Dono

    Comandos só do dono do bot (ficam fora da lista de comandos)
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot

    @staticmethod
    def is_owner(ctx: Context) -> bool:
        return ctx.author.name == config.dev

    @helper("registra um apoio para o ranking de apoiadores do site (só o dono)")
    @usage("para usar: %addapoio <nick> <valor>")
    @command(aliases=["addapoiador", "registrarapoio"])
    async def addapoio(self, ctx: Context, name: str = "", *, value: str = "") -> None:
        if not self.is_owner(ctx):
            return None
        cents = support.parse_reais(value)
        if not name or cents is None:
            return await ctx.reply(f"para usar: {ctx.prefix}addapoio <nick> <valor>, ex.: {ctx.prefix}addapoio fulano 10,50")
        support.add(name, cents)
        # o valor não aparece na resposta: o chat só vê que o apoio entrou
        return await ctx.reply(f"apoio de {name.lstrip('@').lower()} registrado, obrigado! 💜 (o site atualiza em até 5 minutos)")

    @helper("apaga o último apoio registrado de alguém (só o dono)")
    @usage("para usar: %delapoio <nick>")
    @command(aliases=["removerapoio", "desfazerapoio"])
    async def delapoio(self, ctx: Context, name: str = "") -> None:
        if not self.is_owner(ctx):
            return None
        if not name:
            return await ctx.reply(f"para usar: {ctx.prefix}delapoio <nick>")
        if support.undo_last(name) is None:
            return await ctx.reply(f"não tem nenhum apoio registrado de {name.lstrip('@').lower()}")
        return await ctx.reply(f"apaguei o último apoio de {name.lstrip('@').lower()}")


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Apoio(bot))
