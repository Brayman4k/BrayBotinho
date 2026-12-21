# -*- coding: utf-8 -*-
import asyncio
from datetime import date, timedelta

from braybotinho import config, logger
from braybotinho.bot import MIN_FOLLOWERS, BrayBotinho
from braybotinho.cogs.interact import with_badge
from braybotinho.ext.commands import Bucket, Cog, Context, cooldown, command, examples, helper, usage
from braybotinho.ext.i18n import language, ordinal, tr
from braybotinho.ext.usage import CommandUsage, fan_rank, top_fans
from braybotinho.models.user import UserModel
from braybotinho.ext.pyramid import Pyramid
from braybotinho.models.suggestion import add_suggestion
from braybotinho.services.discord import Discord
from braybotinho.utils.time import datetime, timeago


class Misc(Cog):
    """Miscelânea

    Comandos gerais que contém informações básicas sobre o bot
    """

    def __init__(self, bot: BrayBotinho, *, session=None) -> None:
        self.bot = bot
        self.bot.listeners.insert(0, self.listener)
        self.start_time = datetime.utcnow()
        self.discord = Discord(url=config.webhook_url, session=session)
        self.pyramids: dict[str, Pyramid] = {}

    async def component_teardown(self) -> None:
        await self.discord.close()

    async def listener(self, ctx: Context) -> bool:
        pyramid = self.pyramids.get(ctx.channel.name, Pyramid())
        pyramid.update(ctx.author.name, ctx.message.content)
        self.pyramids[ctx.channel.name] = pyramid
        if pyramid and len(pyramid) >= 3:
            await ctx.reply(tr("@{user} fez uma pirâmide de {tamanho} {word}", user=pyramid.user, tamanho=len(pyramid), word=pyramid.word))
            return True
        return False

    @helper("veja as principais informações sobre o bot")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["bot", "info"])
    async def botinfo(self, ctx: Context) -> None:
        channels = len(self.bot.joined)
        commands = len({command.name for command in self.bot.commands.values()})  # sem contar os atalhos
        return await ctx.reply(
            tr("estou conectado em {channels} {canais}, com {commands} comandos, feito por @{dev} com TwitchIO", channels=channels, canais=tr("canal") if channels == 1 else tr("canais"), commands=commands, dev=config.dev)
        )

    @helper("veja quem mais usa o BrayBotinho: os comandos que cada pessoa usou, somando todos os canais")
    @usage("para usar: %fãs [canal] [semana] [@nome]")
    @examples(
        ("%fãs", "as 5 pessoas que mais usaram o bot, em todos os canais"),
        ("%fãs canal", "as 5 que mais usaram o bot neste canal"),
        ("%fãs semana", "as 5 que mais usaram o bot nos últimos 7 dias"),
        ("%fãs @fulano", "a posição de fulano e quantos comandos ele já usou"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["fãs", "fans", "topfãs", "topfas", "rankfãs", "rankfas"])
    async def fas(self, ctx: Context, *, args: str = "") -> None:
        words = [word.lower() for word in args.split()]
        here = any(word in words for word in ("canal", "aqui", "channel", "here"))
        week = any(word in words for word in ("semana", "semanal", "week", "weekly"))
        names = [word.lstrip("@") for word in words if word not in ("canal", "aqui", "semana", "semanal", "channel", "here", "week", "weekly")]
        channel = self.bot.channels.get(ctx.channel.name)
        channel_id = str(channel.id) if here and channel else None
        since = None
        if week:
            since = (date.fromisoformat(CommandUsage.today()) - timedelta(days=6)).isoformat()
        exclude = (str(config.bot_id), str(config.dev_id or ""))
        where = (tr(" neste canal") if channel_id else "") + (tr(" nos últimos 7 dias") if week else "")
        if names:
            name = names[0]
            found = await asyncio.to_thread(fan_rank, name, channel_id, since, exclude)
            if not found:
                return await ctx.reply(tr("{name} ainda não usou nenhum comando do bot{where}", name=name, where=where))
            position, total, people = found
            return await ctx.reply(
                tr("{name} está em {position} entre {people} fãs do BrayBotinho{where}, com {total} {comandos}", name=name, position=ordinal(position), people=people, where=where, total=total, comandos=tr("comando usado") if total == 1 else tr("comandos usados"))
            )
        top = await asyncio.to_thread(top_fans, channel_id, since, exclude)
        if not top:
            return await ctx.reply(tr("ninguém usou comandos do bot{where} ainda", where=where))
        # sem "@" para não notificar todo mundo do ranking
        badges = await asyncio.to_thread(UserModel.badges, [name for name, _ in top])
        entries = " | ".join(
            f"{ordinal(i)} {with_badge(name, badges)} ({total})" for i, (name, total) in enumerate(top, start=1)
        )
        return await ctx.reply(tr("fãs do BrayBotinho{where} (comandos usados): {entries} 🤖", where=where, entries=entries))

    @helper("reporte um bug que está ocorrendo no Bot")
    @usage("para usar: %bug <mensagem>")
    @cooldown(rate=1, per=10, bucket=Bucket.member)
    @command()
    async def bug(self, ctx: Context, *, content: str = "") -> None:
        if not content.strip():
            return await ctx.reply(tr("para usar: {prefix}bug <o que aconteceu>", prefix=ctx.prefix))
        if await self.save_feedback(ctx, "bug", content):
            return await ctx.reply(tr("seu bug foi reportado 🐛"))
        return await ctx.reply(tr("houve um erro pra registrar seu bug, tente mais tarde"))

    async def save_feedback(self, ctx: Context, kind: str, content: str) -> bool:
        """Guarda a sugestão ou o bug no banco (o dono vê no painel) e avisa no Discord, se houver webhook."""
        try:
            await asyncio.to_thread(
                add_suggestion, user_id=str(ctx.author.id), name=ctx.author.name, channel=ctx.channel.name,
                content=content, kind=kind,
            )
        except Exception as error:
            logger.error(f"não deu para guardar {kind}: {error}")
            return False
        if self.discord.url:
            try:
                await self.discord.webhook(name=ctx.author.name, content=f"[{kind} em {ctx.channel.name}] {content.strip()}")
            except Exception as error:
                logger.warning(f"{kind} guardado, mas o webhook do Discord falhou: {error}")
        return True

    @helper("receba o link da lista de comandos ou veja como utilizar um comando específico")
    @usage("para usar: %help <nome_do_comando>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["commands", "ajuda", "comandos"])
    async def help(self, ctx: Context, *, content: str = "") -> None:
        typed_prefix = content.strip().startswith(ctx.prefix)
        content = content.strip().lstrip(ctx.prefix)
        categories = self._help_categories()
        # "%help curiosidades" lista a categoria; "%help %curiosidades" explica o comando de mesmo nome
        category = categories.get(content.lower()) if content and not typed_prefix else None
        if category:
            names = sorted({cmd.name for cmd in self.bot.commands.values() if cmd.component is category})
            return await ctx.reply(f"{tr(self._category_title(category))}: " + " ".join(f"{ctx.prefix}{name}" for name in names))
        command = self.bot.get_command(content) if content else None
        if command:
            aliases = ", ".join([f"{ctx.prefix}{alias}" for alias in command.aliases]) if command.aliases else ""
            reply = f"{ctx.prefix}{command.name}" + (f" ({aliases})" if aliases else "") + f": {tr(command.description)}"
            examples = getattr(command, "examples", ())
            if examples:
                reply += " | ex: " + ", ".join(tr(ex) for ex, _ in examples[:2])
                if config.site_url:
                    reply += tr(" | mais exemplos: {link}", link=f"{config.site_url.rstrip('/')}/comandos#cmd-{command.name}")
            return await ctx.reply(reply)
        if config.doc_url:
            return await ctx.reply(tr("veja todos os comandos: {doc_url}", doc_url=config.doc_url))
        titles = ", ".join(sorted({tr(self._category_title(c)).lower() for c in categories.values()}))
        return await ctx.reply(
            tr("categorias: {titles}. Use {prefix}help <categoria> para ver os comandos ou {prefix}help <comando> para saber o que ele faz", titles=titles, prefix=ctx.prefix)
        )

    @staticmethod
    def _category_title(component) -> str:
        return (component.__doc__ or type(component).__name__).strip().splitlines()[0]

    def _help_categories(self) -> dict:
        """Categorias por título em português (sem acento também) e pelo nome da classe."""
        import unicodedata

        def plain(text: str) -> str:
            return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")

        categories = {}
        for component in self.bot._components.values():
            title = self._category_title(component)
            if title.startswith("_"):  # comandos do dono não aparecem na ajuda
                continue
            with language("en"):
                english = tr(title).lower()
            for key in (title.lower(), plain(title), type(component).__name__.lower(), english):
                categories[key] = component
        return categories

    @helper("me adicione no seu chat")
    @command(aliases=["connect"])
    async def join(self, ctx: Context, name: str = "") -> None:
        if ctx.author.name == config.dev and name:
            twitch_user = await self.bot.fetch_user(name.lstrip("@").rstrip(",").lower())
            if not twitch_user:
                return await ctx.reply(tr("@{name} é um usuário inválido", name=name))
        else:
            twitch_user = await ctx.author.user()
            # A Twitch removeu a lista pública de seguidores em 2023; o total continua público
            if await self.bot.follower_total(twitch_user.id) < MIN_FOLLOWERS:
                return await ctx.reply(tr("infelizmente, só posso me conectar em canais com mais de {MIN_FOLLOWERS} seguidores", MIN_FOLLOWERS=MIN_FOLLOWERS))
        if twitch_user.name in self.bot.joined:
            if ctx.author.name == config.dev:
                return await ctx.reply(tr("eu já estou conectado no chat de @{name}", name=twitch_user.name))
            return await ctx.reply(tr("eu já estou conectado no seu chat"))
        if not await self.bot.add_channel(twitch_user.id, twitch_user.name):
            return await ctx.reply(tr("não consegui entrar no chat, tente de novo mais tarde"))
        await self.discord.webhook(name=twitch_user.name, content="Adicionou o BrayBotinho", avatar=str(twitch_user.profile_image))
        if ctx.author.name == config.dev:
            return await ctx.reply(tr("me conectei ao chat de @{name}", name=twitch_user.name))
        return await ctx.reply(
            tr("me conectei ao seu chat! Para o {prefix}followage funcionar, me dê moderador: /mod {bot}", prefix=ctx.prefix, bot=self.bot.nick)
        )

    @helper("saiba como apoiar o projeto do bot com uma doação")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["apoio", "pix", "doar", "doacao", "doação", "donate", "contribuir", "apoie"])
    async def apoiar(self, ctx: Context) -> None:
        if not (config.support_pix or config.support_url):
            return await ctx.reply(tr("ainda não há uma forma de apoiar o projeto, mas obrigado pela intenção! 💜"))
        ways = []
        if config.support_pix:
            ways.append(f"Pix: {config.support_pix}")
        if config.support_url:
            ways.append(config.support_url)
        return await ctx.reply(
            tr("💜 o {bot} é gratuito e independente. Se quiser ajudar a mantê-lo no ar: ", bot=self.bot.nick)
            + " | ".join(ways)
            + tr(" (é opcional, e os comandos continuam iguais para todo mundo)")
        )

    @helper("receba o link para adicionar o bot no seu chat")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command()
    async def invite(self, ctx: Context) -> None:
        return await ctx.reply(tr("basta enviar: {prefix}join", prefix=ctx.prefix))

    @helper("verifique se o bot está online")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["pong"])
    async def ping(self, ctx: Context) -> None:
        return await ctx.reply("pong 🏓")

    @helper("me reconecte ao seu chat, caso eu tenha sido banido ou algo do tipo")
    @command(aliases=["reconnect"])
    async def rejoin(self, ctx: Context, name: str = "") -> None:
        if ctx.author.name == config.dev and name:
            name = name.lstrip("@").rstrip(",").lower()
        else:
            name = ctx.author.name
        if name in self.bot.channels:
            self.bot.channels[name].start()
        elif ctx.author.name == config.dev:
            return await ctx.reply(tr("eu não estou conectado ao chat de @{name}, {prefix}join", name=name, prefix=ctx.prefix))
        else:
            return await ctx.reply(tr("eu não estou conectado ao seu chat, use {prefix}join", prefix=ctx.prefix))
        await self.bot.part_channel(name)
        if not await self.bot.join_channel(self.bot.channels[name]):
            return await ctx.reply(tr("não consegui me reconectar, tente de novo mais tarde"))
        if ctx.author.name == config.dev:
            return await ctx.reply(tr("me reconectei ao chat de @{name}", name=name))
        return await ctx.reply(tr("me reconectei ao seu chat!"))

    @helper("me remova do seu chat (só o dono do canal)")
    @cooldown(rate=1, per=10, bucket=Bucket.member)
    @command(aliases=["part", "sair", "disconnect"])
    async def leave(self, ctx: Context, name: str = "") -> None:
        # Como no %join/%rejoin: o streamer tira o bot do próprio canal (de qualquer chat em que eu esteja);
        # o dono do bot pode informar outro canal.
        if ctx.author.name == config.dev and name:
            name = name.lstrip("@").rstrip(",").lower()
        else:
            name = ctx.author.name
        channel = self.bot.channels.get(name)
        if not channel:
            if ctx.author.name == config.dev and name != ctx.author.name:
                return await ctx.reply(tr("eu não estou no chat de @{name}", name=name))
            return await ctx.reply(tr("eu não estou no seu chat"))
        if name == ctx.channel.name:
            await ctx.reply(tr("tchau! saí do seu chat 👋"))
        else:
            await ctx.reply(tr("saí do chat de @{name} 👋", name=name))
        await self.bot.part_channel(name)
        await asyncio.to_thread(channel.delete)
        self.bot.channels.pop(name, None)
        self.bot.recent_chatters.pop(str(channel.id), None)
        await self.discord.webhook(name=name, content="Removeu o BrayBotinho")

    @helper("receba o link do site do Bot para mais informações")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["github", "twitter"])
    async def site(self, ctx: Context) -> None:
        if not config.site_url:
            return await ctx.reply(tr("ainda não tenho site"))
        return await ctx.reply(tr("acesse: {site_url}", site_url=config.site_url))

    @helper("faça uma sugestão de recurso para o bot")
    @usage("para usar: %suggest <mensagem>")
    @cooldown(rate=1, per=10, bucket=Bucket.member)
    @command(aliases=["suggestion", "sugestao", "sugestão", "sugerir"])
    async def suggest(self, ctx: Context, *, content: str = "") -> None:
        if not content.strip():
            return await ctx.reply(tr("para usar: {prefix}suggest <sua sugestão>", prefix=ctx.prefix))
        if not await self.save_feedback(ctx, "sugestao", content):
            return await ctx.reply(tr("houve um erro pra registrar sua sugestão, tente mais tarde"))
        return await ctx.reply(tr("sua sugestão foi anotada 💡"))

    @helper("verifique há quanto tempo o bot está online")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command()
    async def uptime(self, ctx: Context) -> None:
        delta = timeago(self.start_time).humanize(translate=True)
        return await ctx.reply(tr("eu estou ligado há {delta}", delta=delta))


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Misc(bot))
