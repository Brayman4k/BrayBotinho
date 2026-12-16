# -*- coding: utf-8 -*-
import asyncio

from braybotinho import config
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Cog, Context, command, examples, helper, usage
from braybotinho.models.custom_command import custom_commands, valid_name


class Settings(Cog):
    """Administração

    Comandos para os moderadores do canal controlarem o bot
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot

    @Cog.guard()
    async def cog_guard(self, ctx: Context) -> bool:
        return ctx.author.is_mod or ctx.author.is_broadcaster or ctx.author.name == config.dev

    @helper("ative um comando")
    @usage("para usar: %enable <nome_do_comando>")
    @command()
    async def enable(self, ctx: Context, name: str) -> None:
        command = self.bot.get_command(name.lower().strip())
        if not command:
            return await ctx.reply("esse comando não existe")
        if self.bot.channels[ctx.channel.name].enable_command(command.name):
            return await ctx.reply(f'"{command.name}" foi ativado')
        return await ctx.reply(f'"{command.name}" já está ativado')

    @helper("desative um comando")
    @usage("para usar: %disable <nome_do_comando>")
    @command()
    async def disable(self, ctx: Context, name: str) -> None:
        command = self.bot.get_command(name.lower().strip())
        if not command:
            return await ctx.reply("esse comando não existe")
        if command.component is self:
            return await ctx.reply(f'"{command.name}" não pode ser desativado')
        if self.bot.channels[ctx.channel.name].disable_command(command.name):
            return await ctx.reply(f'"{command.name}" foi desativado')
        return await ctx.reply(f'"{command.name}" já está desativado')

    @helper("despause o bot")
    @command(no_global_checks=True)
    async def start(self, ctx: Context) -> None:
        if self.bot.channels[ctx.channel.name].start():
            return await ctx.reply("você me ligou ☕")
        return await ctx.reply("já estou ligado ☕")

    @helper("pause o bot")
    @command()
    async def stop(self, ctx: Context) -> None:
        if self.bot.channels[ctx.channel.name].stop():
            return await ctx.reply("você me desligou 💤")


    @helper("crie um comando personalizado no canal (também dá pelo painel do site)")
    @usage("para usar: %addcmd <nome> <resposta>, com {usuario}, {alvo}, {texto}, {contador}, {canal} ou {aleatorio} na resposta")
    @examples(("%addcmd agenda as lives são de segunda a sexta, às 20h", "cria o %agenda"),
              ("%addcmd abraco {usuario} abraçou {alvo} 🤗", "usa variáveis"))
    @command(aliases=["addcom", "criarcmd"])
    async def addcmd(self, ctx: Context, name: str = "", *, response: str = "") -> None:
        await self._save_custom(ctx, name, response, new=True)

    @helper("mude a resposta de um comando personalizado do canal")
    @usage("para usar: %editcmd <nome> <nova resposta>")
    @command(aliases=["editcom"])
    async def editcmd(self, ctx: Context, name: str = "", *, response: str = "") -> None:
        await self._save_custom(ctx, name, response, new=False)

    @helper("apague um comando personalizado do canal")
    @usage("para usar: %delcmd <nome>")
    @command(aliases=["delcom", "apagarcmd"])
    async def delcmd(self, ctx: Context, name: str = "") -> None:
        name = valid_name(name)
        if not name:
            return await ctx.reply(self.delcmd.usage)
        channel = self.bot.channels[ctx.channel.name]
        if await asyncio.to_thread(custom_commands.delete, channel.id, name):
            return await ctx.reply(f"o {ctx.prefix}{name} foi apagado")
        return await ctx.reply(f"o {ctx.prefix}{name} não existe")

    async def _save_custom(self, ctx: Context, name: str, response: str, *, new: bool) -> None:
        if not name or not response.strip():
            return await ctx.reply((self.addcmd if new else self.editcmd).usage)
        channel = self.bot.channels[ctx.channel.name]
        clean = valid_name(name) or name
        problem = await asyncio.to_thread(self.bot.custom_command_problem, channel.id, clean, response.strip(), new=new)
        if problem:
            return await ctx.reply(problem)
        existing = custom_commands.get(channel.id, clean)
        await asyncio.to_thread(
            custom_commands.save, channel.id, clean, response.strip(),
            cooldown=existing.cooldown if existing else 5, mod_only=existing.mod_only if existing else False,
            created_by=ctx.author.name,
        )
        return await ctx.reply(f"o {ctx.prefix}{clean} foi {'criado' if new else 'atualizado'} ✅")


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Settings(bot))
