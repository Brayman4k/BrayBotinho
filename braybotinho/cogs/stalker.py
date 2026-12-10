# -*- coding: utf-8 -*-
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Username, Bucket, Cog, Context, cooldown, command, examples, helper, usage
from braybotinho.services.color import Color
from braybotinho.utils.convert import json_to_dict
from braybotinho.utils.time import timeago

AFKs = json_to_dict("braybotinho//data//afk.json")


class Stalker(Cog):
    """Stalker

    Obtenha informações de outros usuários da Twitch
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot
        self.color_api = Color()

    async def component_teardown(self) -> None:
        await self.color_api.close()

    @helper("saiba há quanto tempo alguém criou sua conta")
    @usage("para usar: %age <nome_do_usuario|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["aa", "age", "creation", "create"])
    async def accountage(self, ctx: Context, name: Username = "") -> None:
        name = name or ctx.author.name

        user = await self.bot.fetch_user(name)
        if not user:
            return await ctx.reply(f"@{name} é um usuário inválido")

        mention = "você" if user.name == ctx.author.name else f"@{user.name}"
        delta = timeago(user.created_at).humanize(short=True)
        date = user.created_at.strftime("%d/%m/%Y")
        return await ctx.reply(f"{mention} criou a conta em {date} (há {delta})")

    @helper("receba o link da foto de perfil de alguém")
    @usage("para usar: %avatar <nome_do_usuario|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["icon", "picture", "photo", "foto"])
    async def avatar(self, ctx: Context, name: Username = "") -> None:
        name = name or ctx.author.name

        user = await self.bot.fetch_user(name)
        if not user:
            return await ctx.reply(f"@{name} é um usuário inválido")

        if user.name == ctx.author.name:
            return await ctx.reply(f"sua foto de perfil: {user.profile_image}")
        if user.name == self.bot.nick:
            return await ctx.reply(f"minha foto de perfil: {user.profile_image}")
        return await ctx.reply(f"foto de perfil de @{user.name}: {user.profile_image}")

    @helper("saiba a cor de alguém")
    @usage("para usar: %color <nome_do_usuario|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["colour", "colors", "cor"])
    async def color(self, ctx: Context, name: Username = "") -> None:
        name = name or ctx.author.name
        if name == ctx.author.name:
            user = ctx.user
        else:
            user = await self.bot.fetch_user_db(name)
            if not user:
                return await ctx.reply(f"@{name} ainda não foi registrado (não usou nenhum comando)")
        if user.settings and not user.settings.mention:
            return await ctx.reply("esse usuário optou por não permitir ser mencionado")
        try:
            color_name = await self.color_api.hex_to_name(code=user.last_color)
        except Exception:
            color_name = ""
        mention = "você" if name == ctx.author.name else f"@{name}"
        colors = ", ".join(user.settings.colors) if user.settings and user.settings.colors else None
        if colors:
            return await ctx.reply(f"{mention} usa a cor {user.last_color} ({color_name}) e salvou as cores {colors}")
        return await ctx.reply(f"{mention} usa a cor {user.last_color} ({color_name})")

    @helper("saiba qual canal alguém seguiu primeiro e por quem ele foi seguido primeiro")
    @usage("para usar: %ff <nome_do_usuario|autor> <nome_do_streamer|canal>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["ff"])
    async def firstfollow(self, ctx: Context, name: Username = "", channel: Username = "") -> None:
        # Desde 2023 a Twitch só mostra os canais que alguém segue com autorização da própria pessoa
        # (user:read:follows), e os seguidores de um canal só para moderadores, do mais novo para o
        # mais antigo. Não dá mais para descobrir o primeiro follow de ninguém.
        return await ctx.reply(
            f"a Twitch não deixa mais bots verem a lista de follows de ninguém, então esse comando parou "
            f"de funcionar (o {ctx.prefix}fa ainda funciona nos canais em que eu sou moderador)"
        )

    async def first_follower(self, broadcaster, *, user_id: str = None):
        """O follow de `user_id` (ou o mais recente do canal, sem `user_id`), ou None."""
        kwargs = {"user": user_id} if user_id else {}
        followers = await broadcaster.fetch_followers(first=1, token_for=self.bot.bot_id, **kwargs)
        async for follow in followers.followers:
            return follow
        return None

    async def can_see_followers(self, broadcaster) -> bool:
        """Sem ser moderador, a Twitch devolve só o total, com a lista vazia. Então: se o canal tem
        seguidores mas a lista volta vazia, o bot não é moderador."""
        followers = await broadcaster.fetch_followers(first=1, token_for=self.bot.bot_id)
        if not followers.total:
            return True  # canal sem nenhum seguidor: a lista vazia é a resposta certa
        async for _ in followers.followers:
            return True
        return False

    @helper("saiba há quanto tempo alguém segue um canal")
    @usage("para usar: %fa <nome_do_usuario|autor> <nome_do_streamer|canal>")
    @examples(
        ("%fa", "há quanto tempo você segue este canal"),
        ("%fa fulano", "há quanto tempo o fulano segue este canal"),
        ("%fa fulano gaules", "há quanto tempo o fulano segue outro canal"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["fa", "followed", "follow"])
    async def followage(self, ctx: Context, name: Username = "", channel: Username = "") -> None:
        name = name or ctx.author.name
        channel = channel or ctx.channel.name

        user = await self.bot.fetch_user(name)
        if not user:
            return await ctx.reply(f"@{name} é um usuário inválido")

        broadcaster = await self.bot.fetch_user(channel)
        if not broadcaster:
            return await ctx.reply(f"@{channel} é um canal inválido")

        mention = "você" if user.name == ctx.author.name else f"@{user.name}"
        mention_channel = "você" if broadcaster.name == ctx.author.name else f"@{broadcaster.name}"
        if user.name == broadcaster.name:
            return await ctx.reply(f"{mention} não pode se seguir")

        # Desde 2023 a Twitch só informa quem segue um canal se o bot for moderador dele
        not_moderator = (
            f"preciso ser moderador do canal de {mention_channel} para ver os follows "
            f"(o streamer pode usar /mod {self.bot.nick})"
        )
        try:
            follow = await self.first_follower(broadcaster, user_id=user.id)
            if not follow and not await self.can_see_followers(broadcaster):
                return await ctx.reply(not_moderator)
        except Exception:
            return await ctx.reply(not_moderator)
        if not follow:
            return await ctx.reply(f"{mention} não segue {mention_channel}")
        delta = timeago(follow.followed_at).humanize(short=True)
        date = follow.followed_at.strftime("%d/%m/%Y")
        return await ctx.reply(f"{mention} seguiu {mention_channel} em {date} (há {delta})")

    @helper("verifique se alguém está AFK")
    @usage("para usar: %isafk <nome_do_usuario>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command()
    async def isafk(self, ctx: Context, name: Username) -> None:
        name = name or ctx.author.name
        if name == self.bot.nick:
            return await ctx.reply("eu sempre estou aqui... observando")
        if name == ctx.author.name:
            return await ctx.reply("você não está AFK... obviamente")
        else:
            user = await self.bot.fetch_user_db(name)
            if not user:
                return await ctx.reply(f"@{name} ainda não foi registrado (não usou nenhum comando)")
        if user.settings and not user.settings.mention:
            return await ctx.reply("esse usuário optou por não permitir ser mencionado")
        if user.status and user.status.offline:
            delta = timeago(user.status.updated_on).humanize(short=True)
            action = [afk for afk in AFKs if afk["alias"] == user.status.alias][0]["isafk"]
            return await ctx.reply(f"@{name} está {action}: {user.status.message} (há {delta})")
        return await ctx.reply(f"@{name} não está AFK")

    @helper("saiba a última vez que alguém foi visto por mim")
    @usage("para usar: %ls <nome_do_usuario>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["ls", "visto"])
    async def lastseen(self, ctx: Context, name: Username) -> None:
        name = name or ctx.author.name
        if name == self.bot.nick:
            return await ctx.reply("eu estou em todos os lugares, a todo momento...")
        if name == ctx.author.name:
            user = ctx.user
        else:
            user = await self.bot.fetch_user_db(name)
            if not user:
                return await ctx.reply(f"@{name} ainda não foi registrado (não usou nenhum comando)")
        if user.settings and not user.settings.mention:
            return await ctx.reply("esse usuário optou por não permitir ser mencionado")
        delta = timeago(user.updated_on).humanize(short=True)
        return await ctx.reply(f"@{name} foi visto em @{user.last_channel} pela última vez: {user.last_message} (há {delta})")

    @helper("veja as informações da live de algum canal")
    @usage("para usar: %live <nome_do_streamer|canal>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["stream"])
    async def live(self, ctx: Context, channel: Username = "") -> None:
        channel = channel or ctx.channel.name
        if channel == self.bot.nick:
            return await ctx.reply("eu sou um bot, não um streamer")

        broadcaster = await self.bot.fetch_user(channel)
        if not broadcaster:
            return await ctx.reply(f"@{channel} é um canal inválido")

        stream = None
        try:
            async for stream in self.bot.fetch_streams(user_ids=[broadcaster.id], first=1):
                break
        except Exception:
            stream = None
        if not stream:
            return await ctx.reply(f"@{channel} está offline")

        mention = "você" if broadcaster.name == ctx.author.name else f"@{broadcaster.name}"
        delta = timeago(stream.started_at).humanize(short=True)
        return await ctx.reply(f"{mention} está streamando {stream.game_name} para {stream.viewer_count} viewers: {stream.title} (há {delta})")


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Stalker(bot))
