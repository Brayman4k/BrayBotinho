# -*- coding: utf-8 -*-
"""Camada de compatibilidade sobre a TwitchIO 3.

Os cogs foram escritos para a TwitchIO 2. Este módulo expõe nomes parecidos
(Cog, Bucket, cooldown, command, check...) implementados com a API da TwitchIO 3,
para que os cogs mudem o mínimo possível.
"""
from __future__ import annotations

from typing import Any, Callable, Optional

from twitchio import ChatMessage, PartialUser, User
from twitchio.ext import commands as _commands
from twitchio.ext.commands import Bot, BucketType, Command, Converter
from twitchio.ext.commands import Component as Cog
from twitchio.ext.commands import Context as TwitchioContext
from twitchio.ext.routines import routine

from braybotinho.models.user import UserModel

__all__ = (
    "Bot",
    "Bucket",
    "examples",
    "Cog",
    "Command",
    "Context",
    "Message",
    "PartialUser",
    "User",
    "Username",
    "check",
    "command",
    "cooldown",
    "helper",
    "routine",
    "usage",
)


class Bucket:
    """Equivalente aos buckets da TwitchIO 2."""

    default = BucketType.default
    user = BucketType.user
    channel = BucketType.channel
    member = BucketType.chatter


def cooldown(*, rate: int, per: float, bucket: BucketType = Bucket.default) -> Callable[[Any], Any]:
    return _commands.cooldown(rate=rate, per=per, key=bucket)


def command(
    name: Optional[str] = None,
    aliases: Optional[list[str]] = None,
    *,
    no_global_checks: bool = False,
    **kwargs: Any,
) -> Callable[[Any], Command]:
    return _commands.command(name=name, aliases=aliases, bypass_global_guards=no_global_checks, **kwargs)


def check(func: Callable[["Context"], bool]) -> Callable[[Any], Any]:
    return _commands.guard(func)


def _set_attr(attr: str, value: str) -> Callable[[Command], Command]:
    def decorator(command: Command) -> Command:
        if not isinstance(command, Command):
            raise TypeError(f"Expected 'twitchio.ext.commands.Command', not '{type(command)}'")
        setattr(command, attr, value)
        return command

    return decorator


def usage(usage: str) -> Callable[[Command], Command]:
    return _set_attr("usage", usage)


def helper(description: str) -> Callable[[Command], Command]:
    return _set_attr("description", description)


def examples(*items: tuple[str, str]) -> Callable[[Command], Command]:
    """Exemplos de uso, como pares (comando, o que acontece). Aparecem no site e no COMANDOS.md."""
    return _set_attr("examples", items)


class Username(Converter[str]):
    """Normaliza um nome de usuário digitado no chat: tira "@", "," final e deixa em minúsculas.

    Substitui o antigo `cog_check` que alterava `ctx.args`, o que não é possível na TwitchIO 3.
    """

    async def convert(self, ctx: TwitchioContext, arg: str) -> str:
        return normalize_name(arg)


def normalize_name(name: str) -> str:
    return name.lstrip("@").rstrip(",").lower()


class Author:
    """Visão do autor de uma mensagem com os nomes usados pelos cogs da TwitchIO 2."""

    def __init__(self, chatter: Any) -> None:
        self._chatter = chatter

    def __getattr__(self, name: str) -> Any:
        return getattr(self._chatter, name)

    def __bool__(self) -> bool:
        return self._chatter is not None

    @property
    def id(self) -> str:
        return self._chatter.id

    @property
    def name(self) -> str:
        return self._chatter.name

    @property
    def color(self) -> str:
        colour = getattr(self._chatter, "colour", None)
        return colour.html if colour else ""

    @property
    def is_mod(self) -> bool:
        return bool(getattr(self._chatter, "moderator", False))

    @property
    def is_broadcaster(self) -> bool:
        return bool(getattr(self._chatter, "broadcaster", False))


class Message:
    """Embrulha `twitchio.ChatMessage` com os atributos da TwitchIO 2 (`content`, `author`, `channel`)."""

    def __init__(self, payload: ChatMessage) -> None:
        self.payload = payload

    def __getattr__(self, name: str) -> Any:
        return getattr(self.payload, name)

    @property
    def content(self) -> str:
        return self.payload.text or ""

    @property
    def author(self) -> Author:
        return Author(self.payload.chatter)

    @property
    def channel(self) -> PartialUser:
        return self.payload.broadcaster


class Context(TwitchioContext):
    user: Optional[UserModel] = None
    response: Any = None

    @property
    def author(self) -> Author:  # type: ignore[override]
        return Author(super().chatter)

    @property
    def message(self) -> Message:  # type: ignore[override]
        return Message(self.payload)

    # A TwitchIO envia com o token do app, o que exige que cada streamer autorize `channel:bot`
    # ou dê moderador ao bot. Enviando com o token de usuário do bot basta `user:write:chat`,
    # como era no IRC: o bot fala em qualquer canal em que entrar.
    # O envio passa pela fila do bot (`BrayBotinho.send_chat`), que espaça as mensagens por canal.
    async def send(self, content: str, *, me: bool = False) -> Any:
        new = (f"/me {content}" if me else content).strip()
        return await self.bot.send_chat(self.channel, new)

    async def reply(self, content: str, *, me: bool = False) -> Any:
        new = (f"/me {content}" if me else content).strip()
        return await self.bot.send_chat(self.channel, new, reply_to=self.payload.id)

    def __iter__(self):
        yield "author", self.author.name if self.author else None
        yield "channel", self.channel.name if self.channel else None
        yield "message", self.message.content if self.payload else None
        yield "command", self.command.name if self.command else None
