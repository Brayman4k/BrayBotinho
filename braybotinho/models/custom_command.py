# -*- coding: utf-8 -*-
"""Comandos personalizados: o streamer cria %loja, %discord, %horario... com o texto que quiser.

Ficam no banco e numa cópia em memória por canal (lida na primeira vez que o canal usa um comando).
A resposta aceita variáveis, trocadas na hora de responder (ver `render`).
"""
from __future__ import annotations

import random
import re
import threading
from dataclasses import dataclass
from typing import Optional

from braybotinho.ext.database import db, to_db_datetime
from braybotinho.models.mixins import utcnow

__all__ = ("CustomCommand", "custom_commands", "valid_name", "render", "MAX_PER_CHANNEL", "MAX_RESPONSE", "VARIABLES")

NAME = re.compile(r"[a-z0-9_]{1,25}")
MAX_PER_CHANNEL = 100
MAX_RESPONSE = 400
DEFAULT_COOLDOWN = 5
MAX_COOLDOWN = 3600
VARIABLES = {
    "usuario": "quem usou o comando",
    "alvo": "a pessoa marcada depois do comando (ou quem usou, se ninguém foi marcado)",
    "texto": "tudo o que foi escrito depois do comando",
    "contador": "quantas vezes o comando já foi usado",
    "canal": "o nome do canal",
    "aleatorio": "um número de 1 a 100 (ou {aleatorio:1-6} para escolher o intervalo)",
}
VARIABLE = re.compile(r"\{(usuario|alvo|texto|contador|canal|aleatorio)(?::(\d{1,6})-(\d{1,6}))?\}", re.IGNORECASE)


@dataclass
class CustomCommand:
    channel_id: str
    name: str
    response: str
    cooldown: int = DEFAULT_COOLDOWN
    mod_only: bool = False
    uses: int = 0
    created_by: str = ""

    def as_dict(self) -> dict:
        return {"nome": self.name, "resposta": self.response, "espera": self.cooldown, "so_mods": self.mod_only, "usos": self.uses}


def valid_name(name: str) -> Optional[str]:
    name = (name or "").strip().lower().lstrip("%!")
    return name if NAME.fullmatch(name) else None


def render(command: CustomCommand, *, user: str, channel: str, text: str = "") -> str:
    text = text.strip()
    first = text.split()[0].lstrip("@").rstrip(",") if text else ""

    def replace(match: re.Match) -> str:
        key = match.group(1).lower()
        if key == "usuario":
            return user
        if key == "alvo":
            return first or user
        if key == "texto":
            return text
        if key == "contador":
            return str(command.uses)
        if key == "canal":
            return channel
        low, high = match.group(2), match.group(3)
        low, high = (int(low), int(high)) if low else (1, 100)
        return str(random.randint(min(low, high), max(low, high)))

    return VARIABLE.sub(replace, command.response).strip()[:500]


class CustomCommands:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._cache: dict[str, dict[str, CustomCommand]] = {}

    def _load(self, channel_id: str) -> dict[str, CustomCommand]:
        channel_id = str(channel_id)
        with self._lock:
            if channel_id in self._cache:
                return self._cache[channel_id]
        rows = db.fetchall("SELECT * FROM custom_commands WHERE channel_id = ? ORDER BY name", (channel_id,))
        commands = {
            row["name"]: CustomCommand(channel_id, row["name"], row["response"], row["cooldown"], bool(row["mod_only"]), row["uses"], row["created_by"])
            for row in rows
        }
        with self._lock:
            return self._cache.setdefault(channel_id, commands)

    def all(self, channel_id: str) -> list[CustomCommand]:
        return list(self._load(channel_id).values())

    def get(self, channel_id: str, name: str) -> Optional[CustomCommand]:
        return self._load(channel_id).get(name)

    def save(self, channel_id: str, name: str, response: str, *, cooldown: int = DEFAULT_COOLDOWN, mod_only: bool = False,
             created_by: str = "") -> CustomCommand:
        commands = self._load(channel_id)
        now = to_db_datetime(utcnow())
        db.execute(
            "INSERT INTO custom_commands (channel_id, name, response, cooldown, mod_only, created_by, created_on, updated_on) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(channel_id, name) DO UPDATE SET "
            "response = excluded.response, cooldown = excluded.cooldown, mod_only = excluded.mod_only, updated_on = excluded.updated_on",
            (str(channel_id), name, response, int(cooldown), int(mod_only), created_by, now, now),
        )
        with self._lock:
            old = commands.get(name)
            commands[name] = CustomCommand(str(channel_id), name, response, int(cooldown), bool(mod_only),
                                           old.uses if old else 0, old.created_by if old else created_by)
            return commands[name]

    def delete(self, channel_id: str, name: str) -> bool:
        commands = self._load(channel_id)
        db.execute("DELETE FROM custom_commands WHERE channel_id = ? AND name = ?", (str(channel_id), name))
        with self._lock:
            return commands.pop(name, None) is not None

    def count_use(self, command: CustomCommand) -> None:
        with self._lock:
            command.uses += 1
        db.execute("UPDATE custom_commands SET uses = uses + 1 WHERE channel_id = ? AND name = ?", (command.channel_id, command.name))

    def forget(self, channel_id: str) -> None:
        with self._lock:
            self._cache.pop(str(channel_id), None)


custom_commands = CustomCommands()
