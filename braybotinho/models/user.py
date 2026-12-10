# -*- coding: utf-8 -*-
"""Usuários, guardados no SQLite.

A interface é a mesma do antigo modelo pynamodb (veja `legado/dynamodb-redis/`): os cogs
continuam usando `user.cookies.stocked`, `user.update_cookie(...)`, `user.pets` etc.
`save()` grava o usuário e todas as partes dele numa única transação.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional

from braybotinho.ext.database import db, from_db_datetime as from_dt, to_db_datetime as to_dt
from braybotinho.models.mixins import DateTimeMixin, utcnow


class DoesNotExist(Exception):
    pass



# ---------------------------------------------------------------------- #
# Atividade no chat (nome, última mensagem, canal e cor)
# ---------------------------------------------------------------------- #
# Toda mensagem do chat atualiza esses campos. Em vez de gravar no banco a cada mensagem, eles
# ficam aqui e são gravados juntos de tempos em tempos (`flush_activity`), num UPDATE só, que
# mexe apenas nessas colunas: os cookies, pets, lembretes etc. do usuário não são regravados.
_activity: dict[str, tuple[str, str, str, str, datetime]] = {}
_activity_lock = threading.Lock()


def record_activity(id: str, *, name: str, last_message: str, last_channel: str, last_color: str) -> None:
    with _activity_lock:
        _activity[str(id)] = (name, last_message or "", last_channel or "", last_color or "", utcnow())


def pending_activity(id: str) -> Optional[tuple[str, str, str, str, datetime]]:
    with _activity_lock:
        return _activity.get(str(id))


def flush_activity() -> int:
    """Grava a atividade guardada. Só atualiza quem já tem cadastro (quem já usou algum comando)."""
    with _activity_lock:
        items = list(_activity.items())
        _activity.clear()
    if not items:
        return 0
    rows = [(name, message, channel, color, to_dt(updated_on), id) for id, (name, message, channel, color, updated_on) in items]
    try:
        with db.transaction() as conn:
            conn.executemany(
                "UPDATE users SET name = ?, last_message = ?, last_channel = ?, last_color = ?, updated_on = ? WHERE id = ?",
                rows,
            )
    except Exception:
        with _activity_lock:  # devolve para a próxima tentativa, sem passar por cima de algo mais novo
            for id, value in items:
                _activity.setdefault(id, value)
        raise
    return len(rows)


def needs_listeners(id: str) -> bool:
    """Se o usuário tem algo que os ouvintes do chat precisam ver (AFK ativo ou lembretes)."""
    row = db.fetchone(
        "SELECT EXISTS(SELECT 1 FROM afk_status WHERE user_id = ?) OR EXISTS(SELECT 1 FROM reminders WHERE user_id = ?) AS needs",
        (str(id), str(id)),
    )
    return bool(row and row["needs"])

@dataclass(eq=False)
class Cookies(DateTimeMixin):
    daily: int = 1
    stocked: int = 0
    streak: int = 0
    count: int = 0
    donated: int = 0
    received: int = 0


@dataclass(eq=False)
class Dungeons(DateTimeMixin):
    main_class: str = ""
    sub_class: str = ""
    wins: int = 0
    defeats: int = 0
    level: int = 1
    experience: int = 0

    @property
    def total(self) -> float:
        return self.wins + self.defeats

    @property
    def _class(self) -> str:
        if self.main_class and self.sub_class:
            return f"{self.main_class}{self.sub_class}"
        if self.main_class:
            return f"{self.main_class}1"
        return None


@dataclass(eq=False)
class Pet(DateTimeMixin):
    specie: str = ""
    name: str = ""

    def __str__(self) -> str:
        return self.name if self.name else self.specie


@dataclass(eq=False)
class Reminder(DateTimeMixin):
    user_id: str = ""  # quem deixou o lembrete
    message: str = ""


@dataclass(eq=False)
class Status(DateTimeMixin):
    online: bool = True
    alias: str = ""
    message: str = ""

    @property
    def offline(self) -> bool:
        return not self.online


@dataclass(eq=False)
class Wedding(DateTimeMixin):
    user_id: str = ""  # com quem casou
    divorced: bool = False


@dataclass(eq=False)
class Settings:
    badge: Optional[str] = None
    block: Optional[bool] = None
    city: Optional[str] = None
    colors: list[str] = field(default_factory=list)
    unmention: Optional[bool] = None
    premium: Optional[int] = None
    team: Optional[str] = None

    @property
    def mention(self) -> bool:
        return not getattr(self, "unmention", False)


def _bool(value) -> Optional[bool]:
    return None if value is None else bool(value)


@dataclass(eq=False)
class UserModel(DateTimeMixin):
    id: str = ""
    name: str = ""
    last_message: str = ""
    last_channel: str = ""
    last_color: str = ""

    cookies: Optional[Cookies] = None
    dungeons: Optional[Dungeons] = None
    settings: Optional[Settings] = None
    status: Optional[Status] = None

    pets: list[Pet] = field(default_factory=list)
    reminders: list[Reminder] = field(default_factory=list)
    weddings: list[Wedding] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.id = str(self.id)

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id={self.id})"

    def __str__(self) -> str:
        return f"@{self.name}"

    @property
    def single(self) -> bool:
        if not self.weddings:
            return True
        return all([wedding.divorced for wedding in self.weddings])

    # ------------------------------------------------------------------ #
    # Leitura e escrita
    # ------------------------------------------------------------------ #

    @classmethod
    def get(cls, id: str) -> UserModel:
        id = str(id)
        row = db.fetchone("SELECT * FROM users WHERE id = ?", (id,))
        if row is None:
            raise DoesNotExist(id)
        user = cls(
            id=row["id"],
            name=row["name"],
            last_message=row["last_message"],
            last_channel=row["last_channel"],
            last_color=row["last_color"],
            created_on=from_dt(row["created_on"]),
            updated_on=from_dt(row["updated_on"]),
        )
        if pending := pending_activity(id):
            user.name, user.last_message, user.last_channel, user.last_color, user.updated_on = pending
        if row := db.fetchone("SELECT * FROM cookies WHERE user_id = ?", (id,)):
            user.cookies = Cookies(
                daily=row["daily"], stocked=row["stocked"], streak=row["streak"], count=row["count"],
                donated=row["donated"], received=row["received"],
                created_on=from_dt(row["created_on"]), updated_on=from_dt(row["updated_on"]),
            )
        if row := db.fetchone("SELECT * FROM dungeons WHERE user_id = ?", (id,)):
            user.dungeons = Dungeons(
                main_class=row["main_class"], sub_class=row["sub_class"], wins=row["wins"],
                defeats=row["defeats"], level=row["level"], experience=row["experience"],
                created_on=from_dt(row["created_on"]), updated_on=from_dt(row["updated_on"]),
            )
        if row := db.fetchone("SELECT * FROM user_settings WHERE user_id = ?", (id,)):
            colors = db.fetchall("SELECT color FROM user_colors WHERE user_id = ? ORDER BY position", (id,))
            user.settings = Settings(
                badge=row["badge"], block=_bool(row["block"]), city=row["city"],
                colors=[color["color"] for color in colors], unmention=_bool(row["unmention"]),
                premium=row["premium"], team=row["team"],
            )
        if row := db.fetchone("SELECT * FROM afk_status WHERE user_id = ?", (id,)):
            user.status = Status(
                online=bool(row["online"]), alias=row["alias"], message=row["message"],
                created_on=from_dt(row["created_on"]), updated_on=from_dt(row["updated_on"]),
            )
        user.pets = [
            Pet(specie=row["specie"], name=row["name"], created_on=from_dt(row["created_on"]), updated_on=from_dt(row["updated_on"]))
            for row in db.fetchall("SELECT * FROM pets WHERE user_id = ? ORDER BY position", (id,))
        ]
        user.reminders = [
            Reminder(user_id=row["from_user_id"], message=row["message"], created_on=from_dt(row["created_on"]), updated_on=from_dt(row["updated_on"]))
            for row in db.fetchall("SELECT * FROM reminders WHERE user_id = ? ORDER BY position", (id,))
        ]
        user.weddings = [
            Wedding(user_id=row["partner_id"], divorced=bool(row["divorced"]), created_on=from_dt(row["created_on"]), updated_on=from_dt(row["updated_on"]))
            for row in db.fetchall("SELECT * FROM weddings WHERE user_id = ? ORDER BY position", (id,))
        ]
        return user

    def save(self) -> None:
        id = self.id
        with db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO users (id, name, last_message, last_channel, last_color, created_on, updated_on)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name, last_message = excluded.last_message,
                    last_channel = excluded.last_channel, last_color = excluded.last_color,
                    updated_on = excluded.updated_on
                """,
                (id, self.name, self.last_message or "", self.last_channel or "", self.last_color or "",
                 to_dt(self.created_on), to_dt(self.updated_on)),
            )

            conn.execute("DELETE FROM cookies WHERE user_id = ?", (id,))
            if c := self.cookies:
                conn.execute(
                    "INSERT INTO cookies VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (id, c.daily, c.stocked, c.streak, c.count, c.donated, c.received, to_dt(c.created_on), to_dt(c.updated_on)),
                )

            conn.execute("DELETE FROM dungeons WHERE user_id = ?", (id,))
            if d := self.dungeons:
                conn.execute(
                    "INSERT INTO dungeons VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (id, d.main_class, d.sub_class or "", d.wins, d.defeats, d.level, d.experience, to_dt(d.created_on), to_dt(d.updated_on)),
                )

            conn.execute("DELETE FROM user_settings WHERE user_id = ?", (id,))
            conn.execute("DELETE FROM user_colors WHERE user_id = ?", (id,))
            if s := self.settings:
                conn.execute(
                    "INSERT INTO user_settings (user_id, badge, block, city, unmention, premium, team) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (id, s.badge, s.block, s.city, s.unmention, s.premium, s.team),
                )
                conn.executemany(
                    "INSERT INTO user_colors VALUES (?, ?, ?)",
                    [(id, i, color) for i, color in enumerate(s.colors or [])],
                )

            conn.execute("DELETE FROM afk_status WHERE user_id = ?", (id,))
            if st := self.status:
                conn.execute(
                    "INSERT INTO afk_status VALUES (?, ?, ?, ?, ?, ?)",
                    (id, st.online, st.alias, st.message, to_dt(st.created_on), to_dt(st.updated_on)),
                )

            conn.execute("DELETE FROM pets WHERE user_id = ?", (id,))
            conn.executemany(
                "INSERT INTO pets VALUES (?, ?, ?, ?, ?, ?)",
                [(id, i, p.name, p.specie, to_dt(p.created_on), to_dt(p.updated_on)) for i, p in enumerate(self.pets or [])],
            )

            conn.execute("DELETE FROM reminders WHERE user_id = ?", (id,))
            conn.executemany(
                "INSERT INTO reminders VALUES (?, ?, ?, ?, ?, ?)",
                [(id, i, r.user_id, r.message, to_dt(r.created_on), to_dt(r.updated_on)) for i, r in enumerate(self.reminders or [])],
            )

            conn.execute("DELETE FROM weddings WHERE user_id = ?", (id,))
            conn.executemany(
                "INSERT INTO weddings VALUES (?, ?, ?, ?, ?, ?)",
                [(id, i, w.user_id, w.divorced, to_dt(w.created_on), to_dt(w.updated_on)) for i, w in enumerate(self.weddings or [])],
            )

    @classmethod
    def create(cls, id: str, **attrs) -> UserModel:
        instance = cls(id=str(id), **attrs)
        instance.save()
        return instance

    @classmethod
    def get_or_raise(cls, id: str, **attrs) -> UserModel:
        return cls.get(str(id))

    @classmethod
    def get_or_none(cls, id: str, **attrs) -> Optional[UserModel]:
        try:
            return cls.get(str(id))
        except DoesNotExist:
            return None

    @classmethod
    def get_or_create(cls, id: str, **attrs) -> UserModel:
        return cls.get_or_none(str(id)) or cls.create(id, **attrs)

    @classmethod
    def update_or_none(cls, id: str, **attrs) -> Optional[UserModel]:
        try:
            instance = cls.get(str(id))
            instance.update_user(**attrs)
            return instance
        except DoesNotExist:
            return None

    @classmethod
    def update_or_create(cls, id: str, **attrs) -> UserModel:
        try:
            instance = cls.get(str(id))
            instance.update_user(**attrs)
            return instance
        except DoesNotExist:
            return cls.create(str(id), **attrs)

    # ------------------------------------------------------------------ #
    # Consultas que o DynamoDB não fazia bem (base para cookie.top / dungeon.rank)
    # ------------------------------------------------------------------ #

    def join_ranking(self, kind: str, channel: str = "") -> None:
        """Marca que o usuário usou o comando `kind` (ex.: "penis"), entrando no ranking geral e no do canal."""
        now = to_dt(utcnow())
        db.execute(
            "INSERT OR IGNORE INTO ranking_participants (kind, user_id, created_on) VALUES (?, ?, ?)",
            (kind, self.id, now),
        )
        if channel:
            db.execute(
                "INSERT OR IGNORE INTO ranking_channel_participants (kind, channel, user_id, created_on) "
                "VALUES (?, ?, ?, ?)",
                (kind, channel, self.id, now),
            )

    @staticmethod
    def ranking_names(kind: str, channel: str = "") -> list[str]:
        """Nomes de quem já usou o comando `kind` (no `channel`, ou em qualquer canal), menos quem usou %unmention."""
        if channel:
            source, where, params = "ranking_channel_participants", "AND r.channel = ?", (kind, channel)
        else:
            source, where, params = "ranking_participants", "", (kind,)
        rows = db.fetchall(
            f"SELECT u.name FROM {source} r JOIN users u ON u.id = r.user_id "
            "LEFT JOIN user_settings s ON s.user_id = u.id "
            f"WHERE r.kind = ? {where} AND COALESCE(s.unmention, 0) = 0",
            params,
        )
        return [row["name"] for row in rows]

    @staticmethod
    def badges(names: list[str]) -> dict[str, str]:
        """Badge (%setbadge) de cada nome que tiver uma, para mostrar nos rankings."""
        if not names:
            return {}
        marks = ",".join("?" * len(names))
        rows = db.fetchall(
            f"SELECT u.name, s.badge FROM users u JOIN user_settings s ON s.user_id = u.id "
            f"WHERE u.name IN ({marks}) AND s.badge IS NOT NULL AND s.badge != ''",
            tuple(names),
        )
        return {row["name"]: row["badge"] for row in rows}

    @staticmethod
    def top_cookies(limit: int = 5, order_by: str = "count") -> list[tuple[str, int]]:
        """Maiores comedores (`count`), doadores (`donated`) ou ganhadores (`received`) de cookies."""
        if order_by not in ("count", "donated", "received"):
            raise ValueError(order_by)
        rows = db.fetchall(
            f"SELECT u.name, c.{order_by} AS total FROM cookies c JOIN users u ON u.id = c.user_id "
            f"LEFT JOIN user_settings s ON s.user_id = u.id "
            f"WHERE c.{order_by} > 0 AND COALESCE(s.unmention, 0) = 0 "
            f"ORDER BY c.{order_by} DESC, u.name LIMIT ?",
            (limit,),
        )
        return [(row["name"], row["total"]) for row in rows]

    @staticmethod
    def top_dungeons(limit: int = 5, order_by: str = "level") -> list[tuple[str, int, int, int]]:
        """Melhores da dungeon por nível (`level`) ou por vitórias (`wins`): (nome, nível, xp, vitórias)."""
        order = {"level": "d.level DESC, d.experience DESC", "wins": "d.wins DESC, d.level DESC"}[order_by]
        rows = db.fetchall(
            "SELECT u.name, d.level, d.experience, d.wins FROM dungeons d JOIN users u ON u.id = d.user_id "
            "LEFT JOIN user_settings s ON s.user_id = u.id "
            f"WHERE COALESCE(s.unmention, 0) = 0 ORDER BY {order}, u.name LIMIT ?",
            (limit,),
        )
        return [(row["name"], row["level"], row["experience"], row["wins"]) for row in rows]

    @staticmethod
    def top_dungeon_defeats(limit: int = 5) -> list[tuple[str, int, int]]:
        """Quem mais perdeu na dungeon: (nome, nível, derrotas)."""
        rows = db.fetchall(
            "SELECT u.name, d.level, d.defeats FROM dungeons d JOIN users u ON u.id = d.user_id "
            "LEFT JOIN user_settings s ON s.user_id = u.id "
            "WHERE COALESCE(s.unmention, 0) = 0 AND d.defeats > 0 ORDER BY d.defeats DESC, d.level DESC, u.name LIMIT ?",
            (limit,),
        )
        return [(row["name"], row["level"], row["defeats"]) for row in rows]

    # ------------------------------------------------------------------ #
    # Regras (iguais às do modelo antigo)
    # ------------------------------------------------------------------ #

    def update_user(self, **attrs) -> bool:
        for attr, value in attrs.items():
            setattr(self, attr, value)
        self.updated_on = utcnow()
        self.save()
        return True

    def update_status(self, *, online: bool, alias: str = "", message: str = "") -> bool:
        if online and not self.status:
            return True
        if online:
            self.status = None
        if not online and not self.status:
            self.status = Status()
        if not online:
            self.status.online = online
            self.status.alias = alias
            self.status.message = message
        self.save()
        return True

    def update_cookie(self, *, daily: bool = False, eat: int = 0, receive: int = 0, donate: int = 0, earnings: int = 0, consume: int = 0) -> bool:
        if not self.cookies:
            self.cookies = Cookies()
        if daily:
            today = utcnow()
            yesterday = today - timedelta(days=1)
            if self.cookies.daily <= 0 and today.date() == self.cookies.updated_on.date():
                return False
            self.cookies.daily -= 1
            self.cookies.stocked += 1
            if self.cookies.updated_on.date() == yesterday.date():
                self.cookies.streak += 1
            else:
                self.cookies.streak = 0
            self.cookies.updated_on = utcnow()
        if eat:
            if self.cookies.stocked < eat:
                return False
            self.cookies.stocked -= eat
            self.cookies.count += eat
        elif receive:
            self.cookies.stocked += receive
            self.cookies.received += receive
        elif donate:
            if self.cookies.stocked < donate:
                return False
            self.cookies.stocked -= donate
            self.cookies.donated += donate
        elif earnings:
            self.cookies.stocked += earnings
        elif consume:
            self.cookies.stocked -= consume
        self.save()
        return True

    def update_dungeon(self, *, main_class: str = None, win: bool = False, defeat: bool = False, experience: int = 0, level_up: bool = False) -> bool:
        if not self.dungeons and main_class:
            self.dungeons = Dungeons(main_class=main_class[:2])
        elif self.dungeons and main_class and not win and not defeat and not experience:
            self.dungeons.main_class = main_class[:2]
            self.dungeons.sub_class = main_class[2]
        elif self.dungeons and not main_class and win and not defeat and experience:
            self.dungeons.wins += 1
            self.dungeons.experience += experience
            self.dungeons.level += int(level_up)
            self.dungeons.updated_on = utcnow()
        elif self.dungeons and not main_class and not win and defeat and not experience:
            self.dungeons.defeats += 1
            self.dungeons.updated_on = utcnow()
        else:
            raise Exception(f"id={self.id} main_class={main_class} win={win} defeat={defeat} level_up={level_up} experience={experience}")
        self.save()
        return True

    def update_settings(
        self, *, badge: str = None, city: str = None, color: str = None, mention: bool = None, clear: str = None,
        team: str = None,
    ) -> bool:
        if not self.settings:
            self.settings = Settings()
        if clear == "colors":
            self.settings.colors = []
        elif clear in ("badge", "city", "team"):
            setattr(self.settings, clear, None)
        elif badge:
            self.settings.badge = badge
        elif city:
            self.settings.city = city
        elif team:
            self.settings.team = team
        elif color:
            if self.settings.colors and len(self.settings.colors) >= 10:
                return False
            elif self.settings.colors:
                self.settings.colors.append(color)
            else:
                self.settings.colors = [color]
        elif mention is not None:
            self.settings.unmention = not mention
        self.save()
        return True

    def add_reminder(self, *, user_id: str, message: str, created_on: Optional[datetime] = None) -> bool:
        if not self.reminders:
            self.reminders = []
        reminder = Reminder(user_id=str(user_id), message=message)
        if created_on:  # ex.: lembrete agendado convertido mantém a data original
            reminder.created_on = created_on
        self.reminders.append(reminder)
        self.save()
        return True

    def remove_reminder(self) -> bool:
        self.reminders = self.reminders[1:]
        self.save()
        return True

    def add_pet(self, *, specie: str) -> bool:
        if not self.pets:
            self.pets = []
        self.pets.append(Pet(specie=specie))
        self.save()
        return True

    def remove_pet(self, pet: Pet) -> bool:
        self.pets.remove(pet)
        self.save()
        return True

    def update_pet(self, pet: Pet, *, name: str) -> bool:
        if pet not in self.pets:
            raise Exception(f"id={self.id} pet={pet} name={name}")
        index = self.pets.index(pet)
        pet.name = name
        self.pets[index] = pet
        self.save()
        return True

    def marry(self, *, user_id: str) -> bool:
        if not self.weddings:
            self.weddings = []
        self.weddings.append(Wedding(user_id=str(user_id)))
        self.save()
        return True

    def divorce(self, *, user_id: str) -> bool:
        if not self.weddings:
            return False
        for wedding in self.weddings:
            if wedding.user_id == str(user_id):
                self.weddings.remove(wedding)
                self.save()
                return True
        else:
            return False
