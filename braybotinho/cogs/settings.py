# -*- coding: utf-8 -*-
import asyncio

from braybotinho import config
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Cog, Context, command, examples, helper, usage
from braybotinho.ext.i18n import LANGUAGES, current_language, parse_language, set_language, tr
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
            return await ctx.reply(tr("esse comando não existe"))
        if self.bot.channels[ctx.channel.name].enable_command(command.name):
            return await ctx.reply(tr("\"{name}\" foi ativado", name=command.name))
        return await ctx.reply(tr("\"{name}\" já está ativado", name=command.name))

    @helper("desative um comando")
    @usage("para usar: %disable <nome_do_comando>")
    @command()
    async def disable(self, ctx: Context, name: str) -> None:
        command = self.bot.get_command(name.lower().strip())
        if not command:
            return await ctx.reply(tr("esse comando não existe"))
        if command.component is self:
            return await ctx.reply(tr("\"{name}\" não pode ser desativado", name=command.name))
        if self.bot.channels[ctx.channel.name].disable_command(command.name):
            return await ctx.reply(tr("\"{name}\" foi desativado", name=command.name))
        return await ctx.reply(tr("\"{name}\" já está desativado", name=command.name))

    @helper("despause o bot")
    @command(no_global_checks=True)
    async def start(self, ctx: Context) -> None:
        if self.bot.channels[ctx.channel.name].start():
            return await ctx.reply(tr("você me ligou ☕"))
        return await ctx.reply(tr("já estou ligado ☕"))

    @helper("pause o bot")
    @command()
    async def stop(self, ctx: Context) -> None:
        if self.bot.channels[ctx.channel.name].stop():
            return await ctx.reply(tr("você me desligou 💤"))

    @helper("escolha a língua em que eu respondo neste canal (português ou inglês)")
    @usage("para usar: %idioma <pt|en>")
    @examples(("%idioma en", "o bot passa a responder em inglês neste canal"), ("%idioma", "mostra a língua atual"))
    @command(aliases=["language", "lang", "lingua", "língua"])
    async def idioma(self, ctx: Context, *, name: str = "") -> None:
        channel = self.bot.channels[ctx.channel.name]
        if not name.strip():
            return await ctx.reply(tr("eu respondo em {idioma} neste canal. Para mudar: {prefix}idioma <pt|en>",
                                      idioma=LANGUAGES[current_language()], prefix=ctx.prefix))
        code = parse_language(name)
        if not code:
            return await ctx.reply(tr("eu ainda não falo essa língua. Para usar: {prefix}idioma <pt|en>", prefix=ctx.prefix))
        channel.language = code
        await asyncio.to_thread(channel.save)
        set_language(code)  # a confirmação já sai na língua nova
        return await ctx.reply(tr("pronto, agora eu respondo em português neste canal ✅"))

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
            return await ctx.reply(tr(self.delcmd.usage))
        channel = self.bot.channels[ctx.channel.name]
        if await asyncio.to_thread(custom_commands.delete, channel.id, name):
            return await ctx.reply(tr("o {prefix}{name} foi apagado", prefix=ctx.prefix, name=name))
        return await ctx.reply(tr("o {prefix}{name} não existe", prefix=ctx.prefix, name=name))

    async def _save_custom(self, ctx: Context, name: str, response: str, *, new: bool) -> None:
        if not name or not response.strip():
            return await ctx.reply(tr((self.addcmd if new else self.editcmd).usage))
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
        return await ctx.reply(tr("o {prefix}{clean} foi {feito} ✅", prefix=ctx.prefix, clean=clean, feito=tr("criado") if new else tr("atualizado")))


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Settings(bot))
