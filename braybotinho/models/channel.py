# -*- coding: utf-8 -*-
"""Canais, guardados no SQLite (mesma interface do antigo modelo pynamodb)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from braybotinho.ext.database import db, from_db_datetime as from_dt, to_db_datetime as to_dt
from braybotinho.models.mixins import DateTimeMixin, utcnow
from braybotinho.models.user import DoesNotExist


@dataclass(eq=False)
class ChannelModel(DateTimeMixin):
    id: str = ""
    name: str = ""
    online: bool = True
    commands_disabled: list[str] = field(default_factory=list)
    mc_server: Optional[str] = None  # servidor de Minecraft do canal (%setmc), ex.: "mc.hypixel.net" ou "play.x.net bedrock"

    def __post_init__(self) -> None:
        self.id = str(self.id)

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id={self.id})"

    def __str__(self) -> str:
        return f"@{self.name}"

    @property
    def offline(self) -> bool:
        return not self.online

    # ------------------------------------------------------------------ #
    # Leitura e escrita
    # ------------------------------------------------------------------ #

    @classmethod
    def _from_row(cls, row) -> ChannelModel:
        commands = db.fetchall(
            "SELECT command FROM channel_disabled_commands WHERE channel_id = ? ORDER BY command", (row["id"],)
        )
        return cls(
            id=row["id"],
            name=row["name"],
            online=bool(row["online"]),
            commands_disabled=[command["command"] for command in commands],
            mc_server=row["mc_server"] if "mc_server" in row.keys() else None,
            created_on=from_dt(row["created_on"]),
            updated_on=from_dt(row["updated_on"]),
        )

    @classmethod
    def get(cls, id: str) -> ChannelModel:
        row = db.fetchone("SELECT * FROM channels WHERE id = ?", (str(id),))
        if row is None:
            raise DoesNotExist(id)
        return cls._from_row(row)

    @classmethod
    def all(cls) -> list[ChannelModel]:
        return [cls._from_row(row) for row in db.fetchall("SELECT * FROM channels ORDER BY name")]

    scan = all  # nome antigo (pynamodb)

    def save(self) -> None:
        self.updated_on = utcnow()
        with db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO channels (id, name, online, created_on, updated_on, mc_server) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name, online = excluded.online, updated_on = excluded.updated_on,
                    mc_server = excluded.mc_server
                """,
                (self.id, self.name, self.online, to_dt(self.created_on), to_dt(self.updated_on), self.mc_server),
            )
            conn.execute("DELETE FROM channel_disabled_commands WHERE channel_id = ?", (self.id,))
            conn.executemany(
                "INSERT INTO channel_disabled_commands VALUES (?, ?)",
                [(self.id, command) for command in dict.fromkeys(self.commands_disabled)],
            )

    def delete(self) -> None:
        """Remove o canal do cadastro (os comandos desativados vão junto; os dados dos usuários ficam)."""
        db.execute("DELETE FROM channels WHERE id = ?", (self.id,))

    @classmethod
    def create(cls, id: str, **attrs) -> ChannelModel:
        instance = cls(id=str(id), **attrs)
        instance.save()
        return instance

    @classmethod
    def get_or_raise(cls, id: str, **attrs) -> ChannelModel:
        return cls.get(str(id))

    @classmethod
    def get_or_none(cls, id: str, **attrs) -> Optional[ChannelModel]:
        try:
            return cls.get(str(id))
        except DoesNotExist:
            return None

    @classmethod
    def get_or_create(cls, id: str, **attrs) -> ChannelModel:
        return cls.get_or_none(str(id)) or cls.create(id, **attrs)

    @classmethod
    def update_or_none(cls, id: str, **attrs) -> Optional[ChannelModel]:
        try:
            instance = cls.get(str(id))
            instance.update_user(**attrs)
            return instance
        except DoesNotExist:
            return None

    @classmethod
    def update_or_create(cls, id: str, **attrs) -> ChannelModel:
        try:
            instance = cls.get(str(id))
            instance.update_user(**attrs)
            return instance
        except DoesNotExist:
            return cls.create(str(id), **attrs)

    # ------------------------------------------------------------------ #
    # Regras (iguais às do modelo antigo)
    # ------------------------------------------------------------------ #

    def update_user(self, **attrs) -> bool:
        for attr, value in attrs.items():
            setattr(self, attr, value)
        self.save()
        return True

    def enable_command(self, command: str) -> bool:
        if command not in self.commands_disabled:
            return False
        self.commands_disabled.remove(command)
        self.save()
        return True

    def disable_command(self, command: str) -> bool:
        if command in self.commands_disabled:
            return False
        self.commands_disabled.append(command)
        self.save()
        return True

    def start(self) -> bool:
        if self.online:
            return False
        self.online = True
        self.save()
        return True

    def stop(self) -> bool:
        if not self.online:
            return False
        self.online = False
        self.save()
        return True
