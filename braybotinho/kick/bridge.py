# -*- coding: utf-8 -*-
"""Ponte entre a Kick e os comandos do bot (fase 1).

Roda no mesmo processo do bot da Twitch. A Kick manda cada mensagem do chat por webhook para
`/kick/webhook` (o Caddy encaminha ao servidor do painel); a ponte confere a assinatura, responde na hora e trata a
mensagem em segundo plano: anota quem falou e, se for um dos comandos liberados, chama o comando com um contexto que
imita o da TwitchIO. As respostas saem pela API de chat da Kick, uma de cada vez por canal.

Os dados de quem usa pela Kick ficam separados dos da Twitch: o ID da pessoa no banco é "kick:<id>". Erros daqui só
vão para o log: nunca param o bot da Twitch.
"""
from __future__ import annotations

import asyncio
import base64
import inspect
import re
import secrets
from collections import OrderedDict
from types import SimpleNamespace
from typing import Any, Optional

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

from braybotinho import logger
from braybotinho.ext.config import config
from braybotinho.kick.api import KickAPI, pkce_pair

__all__ = ("KickBridge", "KickContext", "verify_signature", "PHASE_ONE_COMMANDS")

# comandos liberados na Kick nesta fase: não dependem da Twitch nem da ficha da pessoa
PHASE_ONE_COMMANDS = ("ping", "randomjoke", "killer", "coin", "choice", "roll", "santuario", "boatos")
COOLDOWN = 5.0  # segundos entre usos do mesmo comando pela mesma pessoa no mesmo canal
SEEN_MAX = 2000
EMOTE = re.compile(r"\[emote:\d+:([^\]]+)\]")  # a Kick manda os emotes como [emote:id:nome]


def verify_signature(public_key_pem: str, message_id: str, timestamp: str, body: bytes, signature_b64: str) -> bool:
    """Confere se o webhook veio mesmo da Kick: RSA PKCS#1 v1.5 com SHA-256 sobre "id.timestamp.corpo"."""
    try:
        key = serialization.load_pem_public_key(public_key_pem.encode())
        signed = f"{message_id}.{timestamp}.".encode() + body
        key.verify(base64.b64decode(signature_b64), signed, padding.PKCS1v15(), hashes.SHA256())
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


class KickContext:
    """O pedaço do contexto da TwitchIO que os comandos liberados usam."""

    platform = "kick"

    def __init__(self, bridge: "KickBridge", event: dict[str, Any], command: Any, invoked_with: str) -> None:
        sender = event.get("sender") or {}
        broadcaster = event.get("broadcaster") or {}
        badges = {badge.get("type") for badge in (sender.get("identity") or {}).get("badges") or []}
        self.bridge = bridge
        self.bot = bridge.bot
        self.prefix = config.prefix
        self.command = command
        self.invoked_with = invoked_with
        self.broadcaster_id = int(broadcaster.get("user_id") or 0)
        self.message_id = event.get("message_id")
        is_broadcaster = sender.get("user_id") == broadcaster.get("user_id")
        self.author = SimpleNamespace(
            id=f"kick:{sender.get('user_id')}",
            name=(sender.get("username") or "").lower(),
            display_name=sender.get("username") or "",
            color=(sender.get("identity") or {}).get("username_color") or "",
            is_mod="moderator" in badges or is_broadcaster,
            is_broadcaster=is_broadcaster,
        )
        self.channel = SimpleNamespace(id=f"kick:{self.broadcaster_id}", name=(broadcaster.get("channel_slug") or "").lower())
        self.message = SimpleNamespace(content=event.get("content") or "", author=self.author, channel=self.channel)
        self.user = None

    async def reply(self, content: str) -> None:
        await self.bridge.send(self.broadcaster_id, content, reply_to=self.message_id)

    async def send(self, content: str) -> None:
        await self.bridge.send(self.broadcaster_id, content)


class KickBridge:
    def __init__(self, bot) -> None:
        self.bot = bot
        self.api = KickAPI(
            config.kick_client_id, config.kick_client_secret,
            tokens_path=config.kick_tokens_path, redirect_uri=f"{config.site_url.rstrip('/')}/kick/callback",
        )
        self.channels: dict[int, str] = {}  # ID do canal na Kick -> slug
        self._seen: OrderedDict[str, None] = OrderedDict()
        self._logins: dict[str, str] = {}  # state -> code_verifier, enquanto alguém está autorizando
        self._locks: dict[int, asyncio.Lock] = {}
        self._last_sent: dict[int, float] = {}
        self._last_use: dict[tuple[int, str, str], float] = {}
        self._tasks: set[asyncio.Task] = set()

    @staticmethod
    def configured() -> bool:
        return bool(config.kick_client_id and config.kick_client_secret and config.site_url)

    # ------------------------------------------------------------------ #
    # ciclo de vida
    # ------------------------------------------------------------------ #

    async def start(self) -> None:
        """Descobre os canais do KICK_CHANNELS e garante a assinatura do chat de cada um."""
        try:
            existing = {int(sub.get("broadcaster_user_id") or 0) for sub in await self.api.subscriptions()
                        if sub.get("event") == "chat.message.sent"}
            for slug in config.kick_channels:
                channel = await self.api.channel(slug)
                if not channel:
                    logger.warning(f"kick: não achei o canal {slug}")
                    continue
                broadcaster_id = int(channel["broadcaster_user_id"])
                self.channels[broadcaster_id] = slug
                if broadcaster_id not in existing:
                    await self.api.subscribe_chat(broadcaster_id)
            logger.info(f"kick: ouvindo {len(self.channels)}/{len(config.kick_channels)} canais {sorted(self.channels.values())}")
            if not self.api.bot_user:
                logger.warning(f"kick: a conta do bot ainda não autorizou; abra {config.site_url.rstrip('/')}/kick/entrar")
        except Exception as error:
            logger.error(f"kick: não deu para entrar nos canais: {error}")

    async def close(self) -> None:
        for task in list(self._tasks):
            task.cancel()
        await self.api.close()

    # ------------------------------------------------------------------ #
    # rotas (registradas no servidor do painel)
    # ------------------------------------------------------------------ #

    async def webhook(self, request):
        from aiohttp import web

        body = await request.read()
        headers = request.headers
        message_id = headers.get("Kick-Event-Message-Id", "")
        timestamp = headers.get("Kick-Event-Message-Timestamp", "")
        signature = headers.get("Kick-Event-Signature", "")
        if not await self.authentic(message_id, timestamp, body, signature):
            return web.Response(status=403, text="assinatura inválida")
        if headers.get("Kick-Event-Type") == "chat.message.sent" and not self.already_seen(message_id):
            try:
                import json

                event = json.loads(body)
            except ValueError:
                return web.Response(status=400, text="corpo inválido")
            task = asyncio.create_task(self.handle_chat(event))  # responde já: a Kick não espera o comando rodar
            self._tasks.add(task)
            task.add_done_callback(self._tasks.discard)
        return web.Response(text="ok")

    async def authentic(self, message_id: str, timestamp: str, body: bytes, signature: str) -> bool:
        if not (message_id and timestamp and signature):
            return False
        try:
            if verify_signature(await self.api.public_key(), message_id, timestamp, body, signature):
                return True
            # a Kick pode ter trocado a chave: busca de novo uma vez
            return verify_signature(await self.api.public_key(refresh=True), message_id, timestamp, body, signature)
        except Exception as error:
            logger.warning(f"kick: não deu para conferir a assinatura: {error}")
            return False

    async def entrar(self, request):
        from aiohttp import web

        verifier, challenge = pkce_pair()
        state = secrets.token_urlsafe(24)
        if len(self._logins) > 20:
            self._logins.clear()
        self._logins[state] = verifier
        raise web.HTTPFound(self.api.authorize_url(state, challenge))

    async def callback(self, request):
        from aiohttp import web

        verifier = self._logins.pop(request.query.get("state", ""), None)
        code = request.query.get("code", "")
        if not verifier or not code:
            return web.Response(status=400, text="login expirado ou inválido; tente de novo em /kick/entrar")
        try:
            tokens = await self.api.exchange_code(code, verifier)
        except Exception as error:
            logger.warning(f"kick: login falhou: {error}")
            return web.Response(status=400, text="a Kick recusou o login; tente de novo")
        if not config.kick_bot or tokens.get("name", "").lower() != config.kick_bot:
            return web.Response(status=403, text="só a conta do bot pode autorizar aqui")
        self.api.store_bot_tokens(tokens)
        logger.info(f"kick: conta do bot {tokens['name']} autorizada")
        return web.Response(text="pronto! a conta do bot na Kick foi autorizada, pode fechar esta página")

    # ------------------------------------------------------------------ #
    # mensagens
    # ------------------------------------------------------------------ #

    def already_seen(self, message_id: Optional[str]) -> bool:
        if not message_id:
            return False
        if message_id in self._seen:
            return True
        self._seen[message_id] = None
        if len(self._seen) > SEEN_MAX:
            self._seen.popitem(last=False)
        return False

    def remember(self, event: dict[str, Any]) -> None:
        """Anota quem falou (para o %boatos), no mesmo lugar que a Twitch, com os IDs da Kick."""
        sender = event.get("sender") or {}
        broadcaster_id = (event.get("broadcaster") or {}).get("user_id")
        if not sender.get("user_id") or not broadcaster_id:
            return
        chatters = self.bot.recent_chatters.setdefault(f"kick:{broadcaster_id}", {})
        key = f"kick:{sender['user_id']}"
        chatters.pop(key, None)
        chatters[key] = ((sender.get("username") or "").lower(), asyncio.get_running_loop().time())
        while len(chatters) > 500:
            chatters.pop(next(iter(chatters)))

    async def handle_chat(self, event: dict[str, Any]) -> None:
        try:
            sender = event.get("sender") or {}
            bot_id = self.api.bot_user.get("user_id")
            if bot_id and str(sender.get("user_id")) == str(bot_id):
                return
            self.remember(event)
            text = EMOTE.sub(r"\1", event.get("content") or "").strip()
            if not text.startswith(config.prefix):
                return
            parts = text[len(config.prefix):].split(maxsplit=1)
            if not parts:
                return
            command = self.bot.get_command(parts[0].lower())
            if command is None or command.name not in PHASE_ONE_COMMANDS:
                return
            ctx = KickContext(self, event, command, parts[0].lower())
            key = (ctx.broadcaster_id, ctx.author.id, command.name)
            now = asyncio.get_running_loop().time()
            if now - self._last_use.get(key, -COOLDOWN) < COOLDOWN:
                return
            self._last_use[key] = now
            args, kwargs = parse_arguments(command, parts[1] if len(parts) > 1 else "")
            if args is None:
                return await ctx.reply(f"faltou o texto: {config.prefix}{command.name} <texto>")
            await command._callback(command.component, ctx, *args, **kwargs)
        except Exception as error:
            logger.error(f"kick: erro ao tratar mensagem: {error}", exc_info=error)

    async def send(self, broadcaster_id: int, content: str, *, reply_to: Optional[str] = None) -> None:
        """Uma mensagem de cada vez por canal, com o mesmo intervalo mínimo da Twitch."""
        lock = self._locks.setdefault(broadcaster_id, asyncio.Lock())
        async with lock:
            loop = asyncio.get_running_loop()
            wait = self._last_sent.get(broadcaster_id, 0.0) + config.send_interval - loop.time()
            if wait > 0:
                await asyncio.sleep(wait)
            try:
                await self.api.send_message(broadcaster_id, content, reply_to=reply_to)
            finally:
                self._last_sent[broadcaster_id] = loop.time()


def parse_arguments(command, text: str) -> tuple[Optional[list], dict]:
    """Argumentos do comando a partir do texto, como a TwitchIO faria: palavras para os posicionais e o resto do
    texto para o argumento depois do `*`. Devolve (None, {}) se faltar um argumento obrigatório."""
    words = text.split()
    args: list = []
    kwargs: dict = {}
    parameters = list(inspect.signature(command._callback).parameters.values())[2:]  # sem self e ctx
    for parameter in parameters:
        if parameter.kind is inspect.Parameter.KEYWORD_ONLY:
            rest = " ".join(words)
            if not rest and parameter.default is inspect.Parameter.empty:
                return None, {}
            if rest:
                kwargs[parameter.name] = rest
            break
        if words:
            word = words.pop(0)
            if getattr(parameter.annotation, "__name__", str(parameter.annotation)) == "Username":
                word = word.lstrip("@").lower()
            args.append(word)
        elif parameter.default is inspect.Parameter.empty:
            return None, {}
    return args, kwargs
