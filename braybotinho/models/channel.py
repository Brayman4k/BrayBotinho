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
    valorant_id: Optional[str] = None  # Riot ID do streamer para o %valorant (%setvalorant), ex.: "nome#tag"
    valorant_smurf_id: Optional[str] = None  # conta secundária do streamer, para o %valorantsmurf (%setvalorantsmurf)
    dbd_steam_id: Optional[str] = None  # Steam ID (7656...) do streamer para o %dbd (%setdbd)
    games_everyone: bool = False  # qualquer pessoa pode começar jogos (o padrão é só o streamer e os moderadores)
    language: str = "pt"  # língua das respostas do bot no canal (%idioma ou painel), ver ext/i18n.py
    categories_disabled: list[str] = field(default_factory=list)  # nomes das classes das categorias, ex.: "Game"
    limits: dict[str, dict[str, int]] = field(default_factory=dict)  # {"pergunta": {"cooldown": 30, "daily_max": 50}}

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
        categories = db.fetchall(
            "SELECT category FROM channel_disabled_categories WHERE channel_id = ? ORDER BY category", (row["id"],)
        )
        limits = db.fetchall(
            "SELECT command, cooldown, daily_max FROM channel_command_limits WHERE channel_id = ?", (row["id"],)
        )
        keys = row.keys()
        return cls(
            id=row["id"],
            name=row["name"],
            online=bool(row["online"]),
            commands_disabled=[command["command"] for command in commands],
            mc_server=row["mc_server"] if "mc_server" in keys else None,
            games_everyone=bool(row["games_everyone"]) if "games_everyone" in keys else False,
            valorant_id=row["valorant_id"] if "valorant_id" in keys else None,
            valorant_smurf_id=row["valorant_smurf_id"] if "valorant_smurf_id" in keys else None,
            dbd_steam_id=row["dbd_steam_id"] if "dbd_steam_id" in keys else None,
            language=(row["language"] or "pt") if "language" in keys else "pt",
            categories_disabled=[category["category"] for category in categories],
            limits={limit["command"]: {"cooldown": limit["cooldown"], "daily_max": limit["daily_max"]} for limit in limits},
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
                INSERT INTO channels (id, name, online, created_on, updated_on, mc_server, games_everyone, valorant_id,
                                      valorant_smurf_id, dbd_steam_id, language)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name, online = excluded.online, updated_on = excluded.updated_on,
                    mc_server = excluded.mc_server, games_everyone = excluded.games_everyone,
                    valorant_id = excluded.valorant_id, valorant_smurf_id = excluded.valorant_smurf_id,
                    dbd_steam_id = excluded.dbd_steam_id, language = excluded.language
                """,
                (self.id, self.name, self.online, to_dt(self.created_on), to_dt(self.updated_on), self.mc_server,
                 int(self.games_everyone), self.valorant_id, self.valorant_smurf_id, self.dbd_steam_id, self.language),
            )
            conn.execute("DELETE FROM channel_disabled_commands WHERE channel_id = ?", (self.id,))
            conn.executemany(
                "INSERT INTO channel_disabled_commands VALUES (?, ?)",
                [(self.id, command) for command in dict.fromkeys(self.commands_disabled)],
            )
            conn.execute("DELETE FROM channel_disabled_categories WHERE channel_id = ?", (self.id,))
            conn.executemany(
                "INSERT INTO channel_disabled_categories VALUES (?, ?)",
                [(self.id, category) for category in dict.fromkeys(self.categories_disabled)],
            )
            conn.execute("DELETE FROM channel_command_limits WHERE channel_id = ?", (self.id,))
            conn.executemany(
                "INSERT INTO channel_command_limits VALUES (?, ?, ?, ?)",
                [(self.id, command, limit.get("cooldown", 0), limit.get("daily_max", 0)) for command, limit in self.limits.items()],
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

    def set_category(self, category: str, enabled: bool) -> None:
        if enabled and category in self.categories_disabled:
            self.categories_disabled.remove(category)
        elif not enabled and category not in self.categories_disabled:
            self.categories_disabled.append(category)
        self.save()

    def set_limit(self, command: str, *, cooldown: int = 0, daily_max: int = 0) -> None:
        """Tempo de espera (segundos) e máximo de usos por dia no canal; 0 nos dois apaga o limite."""
        if cooldown or daily_max:
            self.limits[command] = {"cooldown": int(cooldown), "daily_max": int(daily_max)}
        else:
            self.limits.pop(command, None)
        self.save()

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
