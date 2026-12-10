# -*- coding: utf-8 -*-
import asyncio
from datetime import timedelta
from typing import Any, Callable, Coroutine, Optional

import twitchio
from twitchio import eventsub, web
from twitchio.ext.commands import CommandErrorPayload

from bobotinho import logger
from bobotinho.ext.commands import (
    Bot,
    Context,
    Message,
    User,
    routine,
)
from bobotinho.ext.config import config
from bobotinho.ext.exceptions import (
    CheckFailure,
    CommandInvokeError,
    CommandNotFound,
    CommandOnCooldown,
    InvalidArgument,
)
from bobotinho.models.channel import ChannelModel
from bobotinho.models.user import UserModel

# Permissões pedidas para a conta do bot no OAuth da Twitch
BOT_SCOPES = " ".join([
    "user:read:chat",           # ler o chat via EventSub
    "user:write:chat",          # enviar mensagens via API
    "user:bot",                 # aparecer como bot nos canais
    "moderator:read:followers", # followage, quando o bot é moderador do canal
])


class Bobotinho(Bot):
    listeners: list[Callable[[Context], Coroutine[Any, Any, bool]]] = []

    def __init__(self, **kwargs: Any) -> None:
        adapter = web.AiohttpAdapter(
            host=config.oauth_host,
            port=config.oauth_port,
            domain=config.oauth_domain or None,
        )
        super().__init__(
            client_id=config.client_id,
            client_secret=config.secret,
            bot_id=config.bot_id,
            owner_id=config.dev_id or None,
            prefix=config.prefix,
            case_insensitive=True,
            adapter=adapter,
            **kwargs,
        )
        self.channels: dict[str, ChannelModel] = {}
        # canal -> ID da inscrição EventSub do chat (equivale a "estar conectado" no IRC)
        self.joined: dict[str, str] = {}
        self._check_channels_started = False

    # ------------------------------------------------------------------ #
    # Utilidades usadas pelos cogs
    # ------------------------------------------------------------------ #

    @property
    def nick(self) -> str:
        return (self.user.name or "").lower() if self.user else ""

    @property
    def connected_channels(self) -> list[ChannelModel]:
        return [self.channels[name] for name in self.joined if name in self.channels]

    async def fetch_user(self, name: str = None, id: int = None) -> Optional[User]:
        try:
            if name:
                data = await self.fetch_users(logins=[name])
            elif id:
                data = await self.fetch_users(ids=[id])
            else:
                return None
            user = data[0]
            assert user.id is not None
        except Exception:
            return None
        else:
            return user

    async def fetch_user_db(self, name: str = None, id: int = None) -> Optional[UserModel]:
        if name and not id:
            twitch_user = await self.fetch_user(name)
            if not twitch_user:
                return None
            id = twitch_user.id
        return UserModel.get_or_none(id)

    async def wait_for_message(self, check: Callable[[Message], Any], *, timeout: float) -> Message:
        """Equivale ao `wait_for("message", check)` da TwitchIO 2: `check` é síncrono e recebe um `Message`."""

        async def predicate(payload: twitchio.ChatMessage) -> bool:
            return bool(check(Message(payload)))

        payload = await self.wait_for("message", timeout=timeout, predicate=predicate)
        return Message(payload)

    async def send_to(self, channel_name: str, content: str) -> None:
        channel = self.channels.get(channel_name)
        if not channel:
            raise KeyError(channel_name)
        broadcaster = self.create_partialuser(channel.id, channel.name)
        await broadcaster.send_message(content, sender=self.bot_id, token_for=self.bot_id)

    async def join_channel(self, channel: ChannelModel) -> bool:
        if channel.name in self.joined:
            return True
        payload = eventsub.ChatMessageSubscription(broadcaster_user_id=channel.id, user_id=self.bot_id)
        try:
            response = await self.subscribe_websocket(payload=payload)
        except Exception as error:
            logger.error(f"não foi possível entrar no chat de {channel.name}: {error}")
            return False
        if response and response.get("data"):
            self.joined[channel.name] = response["data"][0]["id"]
        else:
            self.joined[channel.name] = ""
        return True

    async def part_channel(self, name: str) -> None:
        subscription_id = self.joined.pop(name, None)
        if subscription_id:
            try:
                await self.delete_websocket_subscription(subscription_id)
            except Exception as error:
                logger.warning(f"erro ao sair do chat de {name}: {error}")

    async def load_modules(self, cogs: list[str]) -> None:
        for cog in cogs:
            module = cog.replace("/", ".")
            await self.load_module(module)

    def is_online(self, message: Message) -> bool:
        channel = self.channels.get(message.channel.name)
        if not channel:
            return False
        return channel.online or message.content.startswith(f"{config.prefix}start")

    def is_enabled(self, ctx: Context, command: str = "") -> bool:
        command_name = command or ctx.command.name
        channel = self.channels.get(ctx.channel.name)
        if not channel:
            return True
        return command_name.lower() not in channel.commands_disabled

    # ------------------------------------------------------------------ #
    # Ciclo de vida
    # ------------------------------------------------------------------ #

    async def setup_hook(self) -> None:
        await self.load_modules([f"{config.cogs_path}.{cog}" for cog in config.cogs])
        channels = await asyncio.to_thread(lambda: list(ChannelModel.scan()))
        self.channels = {channel.name: channel for channel in channels}
        if self.bot_id not in self.tokens:
            return self._log_oauth_instructions()
        await self.join_all_channels()
        self._start_check_channels()

    def _start_check_channels(self) -> None:
        if not self._check_channels_started:
            self.check_channels.start()
            self._check_channels_started = True

    def _log_oauth_instructions(self) -> None:
        base = f"https://{config.oauth_domain}" if config.oauth_domain else f"http://{config.oauth_host}:{config.oauth_port}"
        logger.warning(
            "ainda não há token da conta do bot. Entre na Twitch COM A CONTA DO BOT e acesse: "
            f"{base}/oauth?scopes={BOT_SCOPES.replace(' ', '%20')}"
        )

    async def event_oauth_authorized(self, payload: twitchio.authentication.UserTokenPayload) -> None:
        validated = await self.add_token(payload.access_token, payload.refresh_token)
        if validated.user_id == self.bot_id:
            logger.info("token da conta do bot recebido, entrando nos canais")
            await self.join_all_channels()
            self._start_check_channels()

    async def join_all_channels(self) -> None:
        for channel in list(self.channels.values()):
            await self.join_channel(channel)

    async def close(self, **options: Any) -> None:
        if self._check_channels_started:
            self.check_channels.cancel()
            self._check_channels_started = False
        await super().close(**options)

    async def event_ready(self) -> None:
        logger.info(f"conectado como {self.nick} ({self.bot_id})")

    # ------------------------------------------------------------------ #
    # Comandos e mensagens
    # ------------------------------------------------------------------ #

    def get_context(self, payload: Any, *, cls: Any = None) -> Context:
        return (cls or Context)(payload, bot=self)

    async def before_invoke(self, ctx: Context) -> None:
        if not ctx.user:
            ctx.user = await asyncio.to_thread(
                UserModel.get_or_create,
                ctx.author.id,
                name=ctx.author.name,
                last_message=ctx.message.content,
                last_channel=ctx.channel.name,
                last_color=ctx.author.color,
            )

    async def after_invoke(self, ctx: Context) -> None:
        # TODO: salvar mensagem recebida no Dashbot
        # TODO: salvar mensagem enviada no Dashbot
        ...

    async def global_guard(self, ctx: Context) -> bool:
        return self.is_enabled(ctx)

    async def event_message(self, payload: twitchio.ChatMessage) -> None:
        if payload.chatter.id == self.bot_id:
            return None
        if payload.source_broadcaster is not None:  # mensagem vinda de "chat compartilhado"
            return None
        message = Message(payload)
        if not self.is_online(message):
            return None
        # Remove o caractere invisível que alguns clientes usam para burlar mensagem repetida
        payload.text = (payload.text or "").replace("\U000e0000", "").strip()
        ctx = self.get_context(payload)
        try:
            await self.invoke(ctx)
        except Exception as error:
            logger.error(error, extra={"ctx": dict(ctx)}, exc_info=error)
            return None
        if not ctx.user:
            ctx.user = await asyncio.to_thread(UserModel.get_or_none, ctx.author.id)
        for listener in self.listeners:
            if await listener(ctx):
                return None
        if ctx.user:
            await asyncio.to_thread(
                ctx.user.update_user,
                name=ctx.author.name,
                last_message=ctx.message.content,
                last_channel=ctx.channel.name,
                last_color=ctx.author.color,
            )

    async def event_error(self, payload: twitchio.EventErrorPayload) -> None:
        logger.error(payload.error, exc_info=payload.error)

    async def event_command_error(self, payload: CommandErrorPayload) -> None:
        ctx: Context = payload.context
        error = payload.exception
        if isinstance(error, CommandInvokeError) and error.original is not None:
            error = error.original
        if isinstance(error, CommandNotFound):
            return None
        if isinstance(error, CommandOnCooldown):
            return await ctx.reply(f"aguarde {error.remaining:.1f}s para usar o comando de novo")
        if isinstance(error, CheckFailure):
            return None
        if isinstance(error, NotImplementedError):
            return await ctx.reply("esse comando está temporariamente desativado")
        if isinstance(error, InvalidArgument):
            if ctx.command and getattr(ctx.command, "usage", None):
                return await ctx.reply(ctx.command.usage)
            return await ctx.reply("ocorreu um erro inesperado")
        logger.error(error, extra={"ctx": dict(ctx)}, exc_info=error)
        return await ctx.reply(f"ocorreu um erro inesperado, por favor, reporte o erro usando o comando {ctx.prefix}bug")

    @routine(delta=timedelta(seconds=30), wait_first=True)
    async def check_channels(self) -> None:
        missing = [channel for name, channel in self.channels.items() if name not in self.joined]
        logger.info(f"channels={len(self.joined)}/{len(self.channels)} disconnected_channels={[c.name for c in missing]}")
        for channel in missing:
            await self.join_channel(channel)
