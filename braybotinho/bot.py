# -*- coding: utf-8 -*-
import asyncio
from collections import OrderedDict
from datetime import timedelta
from typing import Any, Callable, Coroutine, Optional

import twitchio
from twitchio import eventsub, web
from twitchio.ext.commands import CommandErrorPayload

import re

from braybotinho import logger
from braybotinho.ext.commands import (
    Bot,
    Context,
    Message,
    User,
    routine,
)
from braybotinho.ext.config import config
from braybotinho.ext.exceptions import (
    CheckFailure,
    CommandInvokeError,
    CommandNotFound,
    CommandOnCooldown,
    InvalidArgument,
)
from braybotinho.ext import twitchio_fix
from braybotinho.ext.database import db
from braybotinho.ext.i18n import set_language, tr
from braybotinho.ext.usage import usage
from braybotinho.models.channel import ChannelModel
from braybotinho.models.custom_command import MAX_PER_CHANNEL, MAX_RESPONSE, CustomCommand, custom_commands, render, valid_name
from braybotinho.models.timer import Timer, timers
from braybotinho.models.user import UserModel, flush_activity, needs_listeners, record_activity
from braybotinho.services import petpat

# Permissões pedidas para a conta do bot no OAuth da Twitch
BOT_SCOPES = " ".join([
    "user:read:chat",           # ler o chat via EventSub
    "user:write:chat",          # enviar mensagens via API
    "user:bot",                 # aparecer como bot nos canais
    "moderator:read:followers", # followage, quando o bot é moderador do canal
    "moderator:read:chatters",  # lista de viewers (%boatos com o chat quieto), quando o bot é moderador
])


# Caracteres invisíveis/de largura zero inseridos por clientes de chat (U+034F, U+200B-U+200D, U+2060, U+FEFF, U+E0000)
INVISIBLE = re.compile("[" + "".join(map(chr, (0x034F, 0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF, 0xE0000))) + "]")
DUPLICATE_BYPASS = chr(0xE0000)  # caractere invisível (tag) aceito pela Twitch
CHAT_DEAD_CHECKS = 2  # verificações (de 30s) sem conexão com o chat antes de entrar de novo nos canais
CHAT_RECONNECTING_CHECKS = 6  # o mesmo, com uma conexão aberta que ainda está refazendo as inscrições
SEEN_MESSAGES = 2000  # IDs de mensagens recentes guardados para não tratar a mesma mensagem duas vezes

twitchio_fix.apply()
RECENT_CHATTERS_MAX = 500  # por canal
NO_BADGE_RETRY = 3600  # depois de a Twitch recusar o token do app num canal, quanto tempo esperar para tentar de novo
ACTIVITY_FLUSH_SECONDS = 5  # de quanto em quanto tempo a atividade do chat é gravada no banco
MIN_FOLLOWERS = 50  # o bot só entra em canais com pelo menos isso de seguidores
# categorias que o painel não deixa desligar inteiras (a ajuda, o %join/%part e os comandos de administração)
FIXED_CATEGORIES = ("Settings", "Misc")
TIMERS_TICK = 60  # de quanto em quanto tempo o bot vê se alguma mensagem automática deve sair (segundos)
LIVE_CHECK_EVERY = 120  # de quanto em quanto tempo pergunta à Twitch quais canais estão ao vivo (segundos)


class BrayBotinho(Bot):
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
        self.painel = None  # painel do streamer no site (braybotinho.web.painel), se configurado
        self.kick = None  # ponte com a Kick (braybotinho.kick.bridge), se configurada
        # canal -> ID da inscrição EventSub do chat (equivale a "estar conectado" no IRC)
        self.joined: dict[str, str] = {}
        self._check_channels_started = False
        self._chat_dead_checks = 0  # verificações seguidas sem conexão com o chat
        # se duas conexões entregarem a mesma mensagem, ela só é tratada uma vez (ver ext/twitchio_fix.py)
        self._seen_messages: OrderedDict[str, None] = OrderedDict()
        self._flush_activity_started = False
        # Fila de envio por canal: a Twitch devolve 429 se o bot (sem moderador) fala rápido demais.
        self._send_locks: dict[str, asyncio.Lock] = {}
        self._no_badge_until: dict[str, float] = {}  # canais onde a Twitch recusou o token do app (sem selo)
        self._last_sent: dict[str, float] = {}
        # canal -> {id do usuário: (nome, horário)}, só em memória
        self.recent_chatters: dict[str, dict[str, tuple[str, float]]] = {}
        # limites do painel: último uso de cada comando por canal e os avisos já dados (para não repetir no chat)
        self._last_use: dict[tuple[str, str], float] = {}
        self._daily_warned: dict[tuple[str, str], str] = {}  # (canal, comando) -> dia do aviso
        self._cooldown_warned: dict[tuple[str, str], float] = {}  # (canal, comando) -> até quando não avisar de novo
        # mensagens automáticas: mensagens no chat por canal, quando cada uma saiu e quem está ao vivo
        self._chat_lines: dict[str, int] = {}
        self._timer_state: dict[int, tuple[float, int]] = {}  # id -> (quando saiu, mensagens no chat naquela hora)
        self._live: set[str] = set()
        self._live_checked = float("-inf")
        self._timers_started = False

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

    async def send_chat(self, broadcaster: twitchio.PartialUser, content: str, *, reply_to: Optional[str] = None) -> Any:
        """Envia uma mensagem respeitando um intervalo mínimo por canal e tentando de novo uma vez após 429.

        Tenta primeiro o token do app: é ele que dá o selo de Chat Bot, e a Twitch aceita onde o bot é
        moderador (ou o streamer autorizou `channel:bot`). Se recusar, usa o token de usuário do bot,
        que funciona em qualquer canal, e só volta a tentar o do app naquele canal depois de uma hora.
        """
        key = str(broadcaster.id)
        lock = self._send_locks.setdefault(key, asyncio.Lock())
        async with lock:
            for attempt in range(2):
                wait = self._last_sent.get(key, 0.0) + config.send_interval - asyncio.get_running_loop().time()
                if wait > 0:
                    await asyncio.sleep(wait)
                try:
                    return await self._send_with_badge(broadcaster, content, reply_to)
                except twitchio.MessageRejectedError as error:
                    # A Twitch recusa a mesma mensagem repetida em menos de 30s; um caractere
                    # invisível no final faz ela passar (o mesmo truque dos clientes de chat).
                    if error.code != "msg_duplicate" or attempt:
                        raise
                    content = f"{content} {DUPLICATE_BYPASS}"
                except twitchio.HTTPException as error:
                    if error.status != 429 or attempt:
                        raise
                    logger.warning(f"429 ao enviar em {broadcaster.name or key}, tentando de novo")
                    await asyncio.sleep(2)
                finally:
                    self._last_sent[key] = asyncio.get_running_loop().time()

    async def _send_with_badge(self, broadcaster: twitchio.PartialUser, content: str, reply_to: Optional[str]) -> Any:
        key = str(broadcaster.id)
        now = asyncio.get_running_loop().time()
        # no próprio canal o selo nunca aparece (o dono do canal não ganha selo), então nem tenta
        use_app = config.chat_badge and key != str(self.bot_id) and self._no_badge_until.get(key, 0.0) <= now
        if use_app:
            try:
                return await broadcaster.send_message(content, sender=self.bot_id, token_for=None, reply_to_message_id=reply_to)
            except twitchio.HTTPException as error:
                if error.status == 429:  # limite de mensagens: quem trata é o send_chat
                    raise
                # 403 é o normal onde o bot não é moderador; qualquer outra recusa também cai no token de usuário,
                # para a mensagem nunca se perder por causa do selo
                if key not in self._no_badge_until:
                    logger.info(f"sem selo de Chat Bot em {broadcaster.name or key} ({error.status}): usando o token de usuário")
                self._no_badge_until[key] = now + NO_BADGE_RETRY
        return await broadcaster.send_message(content, sender=self.bot_id, token_for=self.bot_id, reply_to_message_id=reply_to)

    def remember_chatter(self, payload: twitchio.ChatMessage) -> None:
        """Guarda em memória quem falou em cada chat nos últimos minutos (usado pelo %tinder)."""
        chatters = self.recent_chatters.setdefault(str(payload.broadcaster.id), {})
        chatters.pop(str(payload.chatter.id), None)  # reinsere no fim: o dict fica em ordem de atividade
        chatters[str(payload.chatter.id)] = (payload.chatter.name, asyncio.get_running_loop().time())
        while len(chatters) > RECENT_CHATTERS_MAX:
            chatters.pop(next(iter(chatters)))

    def get_recent_chatters(self, broadcaster_id: str, *, within: float = 600) -> dict[str, str]:
        """{id: nome} de quem falou no chat nos últimos `within` segundos."""
        now = asyncio.get_running_loop().time()
        chatters = self.recent_chatters.get(str(broadcaster_id), {})
        return {id: name for id, (name, seen) in chatters.items() if now - seen <= within}

    async def send_to(self, channel_name: str, content: str) -> None:
        channel = self.channels.get(channel_name)
        if not channel:
            raise KeyError(channel_name)
        await self.send_chat(self.create_partialuser(channel.id, channel.name), content)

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
        if command_name.lower() in channel.commands_disabled:
            return False
        found = self.get_command(command_name.lower()) if command else ctx.command
        component = getattr(found, "component", None)
        return not (component is not None and type(component).__name__ in channel.categories_disabled)

    async def within_limits(self, ctx: Context) -> bool:
        """Tempo de espera e máximo de usos por dia que o streamer definiu no painel para o comando.

        O streamer e os moderadores não têm limite. Quem bate no limite recebe um aviso; os seguintes ficam
        sem resposta até o fim da espera (ou até o dia seguinte), para o bot não lotar o chat de avisos."""
        channel = self.channels.get(ctx.channel.name)
        command = ctx.command.name
        limit = channel.limits.get(command) if channel else None
        if not limit:
            return True
        author = ctx.author
        if getattr(author, "is_mod", False) or getattr(author, "is_broadcaster", False):
            return True
        key = (channel.id, command)
        daily_max = limit.get("daily_max", 0)
        if daily_max and await asyncio.to_thread(usage.count, channel.id, command) >= daily_max:
            today = usage.today()
            if self._daily_warned.get(key) != today:
                self._daily_warned[key] = today
                await ctx.reply(tr("o {prefix}{command} já foi usado {daily_max} vezes hoje neste canal, que é o limite do dia. Volta amanhã!", prefix=ctx.prefix, command=command, daily_max=daily_max))
            return False
        cooldown = limit.get("cooldown", 0)
        if cooldown:
            now = asyncio.get_running_loop().time()
            remaining = cooldown - (now - self._last_use.get(key, -cooldown))
            if remaining > 0:
                if self._cooldown_warned.get(key, 0.0) <= now:
                    self._cooldown_warned[key] = now + remaining
                    await ctx.reply(tr("o {prefix}{command} pode ser usado de novo neste canal daqui a {remaining:.0f}s", prefix=ctx.prefix, command=command, remaining=remaining))
                return False
        return True

    def record_use(self, ctx: Context) -> None:
        channel = self.channels.get(ctx.channel.name)
        if not channel or not ctx.command:
            return
        self._last_use[(channel.id, ctx.command.name)] = asyncio.get_running_loop().time()
        usage.record(channel.id, ctx.command.name)
        usage.record_fan(channel.id, ctx.author.id, ctx.author.name)

    def _channel_ids(self) -> set[str]:
        return {str(channel.id) for channel in self.channels.values()}

    def is_channel_mod(self, ctx: Context) -> bool:
        author = ctx.author
        return bool(getattr(author, "is_mod", False) or getattr(author, "is_broadcaster", False) or author.name == config.dev)

    def custom_command_problem(self, channel_id: str, name: str, response: str, *, new: bool) -> Optional[str]:
        """O que impede salvar o comando personalizado (None se estiver tudo certo)."""
        if not valid_name(name):
            return tr("o nome pode ter só letras sem acento, números e _ (até 25)")
        if self.get_command(name):
            return tr("já existe um comando do bot chamado {prefix}{name}", prefix=config.prefix, name=name)
        if not response.strip():
            return tr("falta a resposta do comando")
        if len(response) > MAX_RESPONSE:
            return tr("a resposta pode ter até {maximo} caracteres", maximo=MAX_RESPONSE)
        existing = custom_commands.get(channel_id, name)
        if new and existing:
            return tr("o {prefix}{name} já existe, use {prefix}editcmd para mudar", prefix=config.prefix, name=name)
        if not new and not existing:
            return tr("o {prefix}{name} não existe, use {prefix}addcmd para criar", prefix=config.prefix, name=name)
        if new and len(custom_commands.all(channel_id)) >= MAX_PER_CHANNEL:
            return tr("o canal já tem {maximo} comandos personalizados, o máximo", maximo=MAX_PER_CHANNEL)
        return None

    async def run_custom_command(self, ctx: Context) -> bool:
        """Responde se a mensagem for um comando personalizado do canal. Os comandos do bot têm prioridade.

        Quem não pode usar (comando só para mods) ou está no tempo de espera fica sem resposta, como nos outros bots."""
        text = ctx.message.content or ""
        if not text.startswith(config.prefix):
            return False
        parts = text[len(config.prefix):].split(maxsplit=1)
        if not parts:
            return False
        name = parts[0].lower()
        channel = self.channels.get(ctx.channel.name)
        if not channel or self.get_command(name):
            return False
        command = await asyncio.to_thread(custom_commands.get, channel.id, name)
        if not command:
            return False
        is_mod = self.is_channel_mod(ctx)
        if command.mod_only and not is_mod:
            return True
        key = (channel.id, f"+{name}")
        now = asyncio.get_running_loop().time()
        if not is_mod and command.cooldown and now - self._last_use.get(key, -command.cooldown) < command.cooldown:
            return True
        self._last_use[key] = now
        await asyncio.to_thread(custom_commands.count_use, command)
        usage.record(channel.id, name)
        usage.record_fan(channel.id, ctx.author.id, ctx.author.name)
        await ctx.send(render(command, user=ctx.author.name, channel=channel.name, text=parts[1] if len(parts) > 1 else ""))
        return True

    async def add_channel(self, user_id: str, name: str) -> Optional[ChannelModel]:
        """Cadastra o canal e entra no chat (o mesmo do %join). Devolve None se a Twitch não deixou entrar."""
        channel = await asyncio.to_thread(ChannelModel.create, id=str(user_id), name=name, online=True)
        self.channels[name] = channel
        if not await self.join_channel(channel):
            return None
        return channel

    async def follower_total(self, user_id: str) -> int:
        followers = await self.create_partialuser(str(user_id)).fetch_followers(first=1, token_for=self.bot_id)
        return followers.total

    # ------------------------------------------------------------------ #
    # Ciclo de vida
    # ------------------------------------------------------------------ #

    async def setup_hook(self) -> None:
        await self.load_modules([f"{config.cogs_path}.{cog}" for cog in config.cogs])
        if not self._flush_activity_started:
            self.flush_activity_routine.start()
            self._flush_activity_started = True
        channels = await asyncio.to_thread(lambda: list(ChannelModel.all()))
        self.channels = {channel.name: channel for channel in channels}
        await self._start_kick()
        await self._start_painel()
        if self.bot_id not in self.tokens:
            return self._log_oauth_instructions()
        await self.join_all_channels()
        petpat.waiting(self)
        self._start_check_channels()

    async def _start_kick(self) -> None:
        """Kick (em teste): a ponte precisa existir antes do painel, que recebe as rotas dela."""
        from braybotinho.kick.bridge import KickBridge

        if self.kick or not KickBridge.configured():
            return
        try:
            self.kick = KickBridge(self)
            task = asyncio.create_task(self.kick.start())  # não segura a Twitch esperando a Kick
            self._kick_start = task
        except Exception as error:  # o bot da Twitch funciona sem a Kick
            logger.error(f"não deu para ligar a Kick: {error}")
            self.kick = None

    async def _start_painel(self) -> None:
        if self.painel or not (config.painel_secret and config.site_url):
            return
        from braybotinho.web.painel import Painel

        try:
            self.painel = Painel(self, secret=config.painel_secret, site_url=config.site_url, port=config.painel_port)
            await self.painel.start()
        except Exception as error:  # o bot funciona sem o painel
            logger.error(f"não deu para ligar o painel do site: {error}")
            self.painel = None

    def _start_check_channels(self) -> None:
        if not self._check_channels_started:
            self.check_channels.start()
            self._check_channels_started = True
        if not self._timers_started:
            self.send_timers.start()
            self._timers_started = True

    def _log_oauth_instructions(self) -> None:
        base = f"https://{config.oauth_domain}" if config.oauth_domain else f"http://{config.oauth_host}:{config.oauth_port}"
        logger.warning(
            "ainda não há token da conta do bot. Entre na Twitch COM A CONTA DO BOT e acesse: "
            f"{base}/oauth?scopes={BOT_SCOPES.replace(' ', '%20')}"
        )

    async def event_oauth_authorized(self, payload: twitchio.authentication.UserTokenPayload) -> None:
        validated = await self.add_token(payload.access_token, payload.refresh_token)
        # A TwitchIO só grava os tokens no close(); salvar já evita perder a autorização se o processo cair.
        await self.save_tokens()
        if validated.user_id == self.bot_id:
            logger.info("token da conta do bot recebido e salvo, entrando nos canais")
            await self.join_all_channels()
            self._start_check_channels()

    async def join_all_channels(self) -> None:
        channels = await asyncio.to_thread(ChannelModel.all)
        self.channels = {channel.name: channel for channel in channels}
        logger.info(f"entrando em {len(self.channels)} canal(is): {', '.join(self.channels) or '-'}")
        for channel in list(self.channels.values()):
            await self.join_channel(channel)

    async def close(self, **options: Any) -> None:
        # a TwitchIO chama o close duas vezes ao desligar (no fim do start e ao sair do "async with")
        if getattr(self, "_closed_once", False):
            return
        self._closed_once = True
        petpat.forget()
        if self._check_channels_started:
            self.check_channels.cancel()
            self._check_channels_started = False
        if self._timers_started:
            self.send_timers.cancel()
            self._timers_started = False
        if self._flush_activity_started:
            self.flush_activity_routine.cancel()
            self._flush_activity_started = False
        if self.painel:
            await self.painel.stop()
        if self.kick:
            await self.kick.close()
        await super().close(**options)
        try:  # o que ainda não foi gravado não se perde ao desligar
            flush_activity()
            usage.flush()
        except Exception as error:
            logger.error(f"não deu para gravar a atividade pendente ao desligar: {error}")
        db.close()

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
        # o comando pode gravar a ficha: que ela saia já com a mensagem atual
        ctx.user.name = ctx.author.name
        ctx.user.last_message = ctx.message.content
        ctx.user.last_channel = ctx.channel.name
        ctx.user.last_color = ctx.author.color
        # passou por todas as verificações e vai rodar: conta para o limite do dia e para as estatísticas
        self.record_use(ctx)

    async def after_invoke(self, ctx: Context) -> None:
        # TODO: salvar mensagem recebida no Dashbot
        # TODO: salvar mensagem enviada no Dashbot
        ...

    async def global_guard(self, ctx: Context) -> bool:
        return self.is_enabled(ctx) and await self.within_limits(ctx)

    def already_seen(self, message_id: Optional[str]) -> bool:
        """Se esta mensagem já foi tratada (a Twitch entregou de novo, por outra conexão)."""
        if not message_id:
            return False
        if message_id in self._seen_messages:
            return True
        self._seen_messages[message_id] = None
        if len(self._seen_messages) > SEEN_MESSAGES:
            self._seen_messages.popitem(last=False)
        return False

    def use_channel_language(self, name: str) -> None:
        """As respostas a partir daqui (nesta tarefa) saem na língua escolhida pelo canal."""
        channel = self.channels.get(name)
        set_language(channel.language if channel else None)

    async def event_message(self, payload: twitchio.ChatMessage) -> None:
        if payload.chatter.id == self.bot_id:
            return None
        if payload.source_broadcaster is not None:  # mensagem vinda de "chat compartilhado"
            return None
        if self.already_seen(payload.id):
            return None
        message = Message(payload)
        self.use_channel_language(payload.broadcaster.name)
        self.remember_chatter(payload)
        broadcaster_id = str(payload.broadcaster.id)
        self._chat_lines[broadcaster_id] = self._chat_lines.get(broadcaster_id, 0) + 1
        if broadcaster_id in self._channel_ids():
            usage.record_message(broadcaster_id, str(payload.chatter.id), payload.chatter.name or "")
        if not self.is_online(message):
            return None
        await petpat.hear(broadcaster_id, payload.chatter.id, payload.chatter.name)
        # Remove os caracteres invisíveis que clientes de chat usam para burlar "mensagem repetida"
        # (Chatterino usa U+E0000; 7TV/BTTV e outros usam U+034F, que aparecia como "@͏" no %fa)
        payload.text = INVISIBLE.sub("", payload.text or "").strip()
        ctx = self.get_context(payload)
        try:
            if not await self.run_custom_command(ctx):
                await self.invoke(ctx)
        except Exception as error:
            logger.error(error, extra={"ctx": dict(ctx)}, exc_info=error)
            return None
        # nome, última mensagem, canal e cor: guardados e gravados em lote (ver flush_activity)
        record_activity(
            ctx.author.id,
            name=ctx.author.name,
            last_message=ctx.message.content,
            last_channel=ctx.channel.name,
            last_color=ctx.author.color,
        )
        # só carrega a ficha inteira quando os ouvintes precisam dela (AFK ou lembretes pendentes)
        if not ctx.user and await asyncio.to_thread(needs_listeners, ctx.author.id):
            ctx.user = await asyncio.to_thread(UserModel.get_or_none, ctx.author.id)
        for listener in self.listeners:
            if await listener(ctx):
                return None

    async def event_error(self, payload: twitchio.EventErrorPayload) -> None:
        logger.error(payload.error, exc_info=payload.error)

    async def event_command_error(self, payload: CommandErrorPayload) -> None:
        ctx: Context = payload.context
        self.use_channel_language(ctx.channel.name)
        error = payload.exception
        if isinstance(error, CommandInvokeError) and error.original is not None:
            error = error.original
        if isinstance(error, CommandNotFound):
            return None
        if isinstance(error, twitchio.HTTPException) and error.status == 429:
            # Responder "ocorreu um erro" também bateria no limite; só registra.
            return logger.warning(f"mensagem descartada por limite da Twitch (429): {dict(ctx)}")
        if isinstance(error, twitchio.MessageRejectedError):
            # Mensagem barrada pela Twitch (AutoMod, duplicada, canal em modo restrito): avisar também seria barrado.
            return logger.warning(f"mensagem recusada pela Twitch ({error.code}): {dict(ctx)}")
        if isinstance(error, CommandOnCooldown):
            return await ctx.reply(tr("aguarde {remaining:.1f}s para usar o comando de novo", remaining=error.remaining))
        if isinstance(error, CheckFailure):
            return None
        if isinstance(error, NotImplementedError):
            return await ctx.reply(tr("esse comando está temporariamente desativado"))
        if isinstance(error, InvalidArgument):
            if ctx.command and getattr(ctx.command, "usage", None):
                return await ctx.reply(tr(ctx.command.usage))
            return await ctx.reply(tr("ocorreu um erro inesperado"))
        logger.error(error, extra={"ctx": dict(ctx)}, exc_info=error)
        return await ctx.reply(tr("ocorreu um erro inesperado, por favor, reporte o erro usando o comando {prefix}bug", prefix=ctx.prefix))

    @routine(delta=timedelta(seconds=ACTIVITY_FLUSH_SECONDS), wait_first=True)
    async def flush_activity_routine(self) -> None:
        try:
            await asyncio.to_thread(flush_activity)
            await asyncio.to_thread(usage.flush)
        except Exception as error:
            logger.error(f"não deu para gravar a atividade do chat: {error}")

    def due_timers(self, now: float) -> list[tuple[Timer, ChannelModel]]:
        """As mensagens automáticas que devem sair agora (no máximo uma por canal por vez).

        A primeira vez que o bot vê uma mensagem, só marca a hora: ela sai depois de um intervalo inteiro."""
        by_id = {str(channel.id): channel for channel in self.channels.values()}
        due, used = [], set()
        for timer in timers.active():
            channel = by_id.get(timer.channel_id)
            if not channel or not channel.online or channel.name not in self.joined:
                continue
            lines = self._chat_lines.get(timer.channel_id, 0)
            state = self._timer_state.get(timer.id)
            if state is None:
                self._timer_state[timer.id] = (now, lines)
                continue
            last, lines_then = state
            if now - last < timer.interval * 60 or lines - lines_then < timer.min_lines:
                continue
            if timer.live_only and timer.channel_id not in self._live:
                continue
            if timer.channel_id in used:
                continue
            used.add(timer.channel_id)
            self._timer_state[timer.id] = (now, lines)
            due.append((timer, channel))
        return due

    async def refresh_live(self, now: float) -> None:
        wanted = sorted({t.channel_id for t in timers.active() if t.live_only})
        if not wanted or now - self._live_checked < LIVE_CHECK_EVERY:
            return
        live = set()
        for start in range(0, len(wanted), 100):
            async for stream in self.fetch_streams(user_ids=wanted[start:start + 100], type="live", first=100):
                live.add(str(stream.user.id))
        self._live, self._live_checked = live, now

    @routine(delta=timedelta(seconds=TIMERS_TICK), wait_first=True)
    async def send_timers(self) -> None:
        now = asyncio.get_running_loop().time()
        try:
            await asyncio.to_thread(timers.active)  # a primeira leitura do banco fica fora do loop
            await self.refresh_live(now)
        except Exception as error:
            logger.warning(f"mensagens automáticas: não deu para ver quem está ao vivo ({error})")
        for timer, channel in self.due_timers(now):
            content = render(CustomCommand(timer.channel_id, "", timer.message), user=channel.name, channel=channel.name)
            try:
                await self.send_to(channel.name, content)
            except Exception as error:
                logger.warning(f"mensagem automática {timer.id} não saiu em {channel.name}: {error}")

    def chat_connected(self) -> bool:
        """Se há uma conexão EventSub aberta e com inscrições (é por ela que chegam as mensagens do chat)."""
        sockets = [socket for pair in self._websockets.values() for socket in pair.values()]
        return any(socket.connected and socket.subscription_count for socket in sockets)

    def chat_reconnecting(self) -> bool:
        """Se há uma conexão aberta, ainda sem inscrições: a TwitchIO reconectou e está refazendo as inscrições.

        Em 18/12/2026 a conexão caiu, a TwitchIO abriu outra e começou a refazer as inscrições, mas o vigia só
        esperava 1 minuto, fechou essa conexão no meio do caminho e o bot ficou uns 2 minutos sem ouvir o chat."""
        sockets = [socket for pair in self._websockets.values() for socket in pair.values()]
        return any(socket.connected for socket in sockets)

    async def reset_chat(self) -> None:
        """Fecha o que sobrou da conexão com o chat e esquece as inscrições, para entrar de novo em todos os canais.

        Em 15/12/2026 a Twitch pediu uma troca de conexão, as inscrições não passaram para a nova, ela fechou
        e a TwitchIO não abriu outra: o bot ficou 4 horas sem ouvir o chat, achando que estava em todos os canais."""
        for pair in list(self._websockets.values()):
            for socket in list(pair.values()):
                try:
                    await socket.close()
                except Exception as error:
                    logger.warning(f"erro ao fechar a conexão antiga com o chat: {error}")
            pair.clear()
        self.joined.clear()

    @routine(delta=timedelta(seconds=30), wait_first=True)
    async def check_channels(self) -> None:
        try:
            if self.joined and not self.chat_connected():
                self._chat_dead_checks += 1
                # 1 minuto sem conexão não é só uma troca normal em andamento; com a conexão aberta refazendo as
                # inscrições, espera até 3 minutos antes de recomeçar do zero
                limit = CHAT_RECONNECTING_CHECKS if self.chat_reconnecting() else CHAT_DEAD_CHECKS
                if self._chat_dead_checks >= limit:
                    logger.warning("a conexão com o chat caiu e não voltou sozinha; entrando de novo em todos os canais")
                    await self.reset_chat()
                    self._chat_dead_checks = 0
            else:
                self._chat_dead_checks = 0
            missing = [channel for name, channel in self.channels.items() if name not in self.joined]
            logger.info(f"channels={len(self.joined)}/{len(self.channels)} disconnected_channels={[c.name for c in missing]}")
            for channel in missing:
                await self.join_channel(channel)
        except Exception as error:  # a verificação não pode parar de rodar
            logger.error(f"erro ao verificar os canais: {error}")
