# -*- coding: utf-8 -*-
"""Mensagens automáticas: o bot manda um texto no chat a cada tantos minutos (ex.: "sigam o canal!").

Para não falar sozinho, só manda se o chat teve um mínimo de mensagens desde a última vez e, por padrão,
só com a live no ar. Quem envia é `BrayBotinho.send_timers`.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Optional

from braybotinho.ext.database import db, to_db_datetime
from braybotinho.models.mixins import utcnow

__all__ = ("Timer", "timers", "INTERVALS", "MAX_PER_CHANNEL", "MAX_MESSAGE", "MAX_LINES")

INTERVALS = (5, 10, 15, 20, 30, 45, 60, 90, 120)  # minutos
MAX_PER_CHANNEL = 10
MAX_MESSAGE = 400
MAX_LINES = 100


@dataclass
class Timer:
    id: int
    channel_id: str
    message: str
    interval: int = 15
    min_lines: int = 5
    live_only: bool = True
    enabled: bool = True

    def as_dict(self) -> dict:
        return {"id": self.id, "mensagem": self.message, "intervalo": self.interval, "linhas": self.min_lines,
                "so_ao_vivo": self.live_only, "ativa": self.enabled}


class Timers:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._cache: Optional[dict[int, Timer]] = None

    def _all(self) -> dict[int, Timer]:
        with self._lock:
            if self._cache is not None:
                return self._cache
        rows = db.fetchall("SELECT * FROM timers ORDER BY id")
        loaded = {row["id"]: Timer(row["id"], row["channel_id"], row["message"], row["interval"], row["min_lines"],
                                   bool(row["live_only"]), bool(row["enabled"])) for row in rows}
        with self._lock:
            if self._cache is None:
                self._cache = loaded
            return self._cache

    def of(self, channel_id: str) -> list[Timer]:
        return [t for t in self._all().values() if t.channel_id == str(channel_id)]

    def active(self) -> list[Timer]:
        return [t for t in self._all().values() if t.enabled]

    def get(self, channel_id: str, id: int) -> Optional[Timer]:
        timer = self._all().get(int(id))
        return timer if timer and timer.channel_id == str(channel_id) else None

    def save(self, channel_id: str, message: str, *, interval: int, min_lines: int, live_only: bool, enabled: bool,
             id: Optional[int] = None) -> Timer:
        cache = self._all()
        now = to_db_datetime(utcnow())
        values = (message, int(interval), int(min_lines), int(live_only), int(enabled), now)
        if id is None:
            cursor = db.execute(
                "INSERT INTO timers (message, interval, min_lines, live_only, enabled, updated_on, channel_id, created_on) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", values + (str(channel_id), now),
            )
            id = cursor.lastrowid
        else:
            db.execute(
                "UPDATE timers SET message = ?, interval = ?, min_lines = ?, live_only = ?, enabled = ?, updated_on = ? "
                "WHERE id = ? AND channel_id = ?", values + (int(id), str(channel_id)),
            )
        timer = Timer(int(id), str(channel_id), message, int(interval), int(min_lines), bool(live_only), bool(enabled))
        with self._lock:
            cache[timer.id] = timer
        return timer

    def delete(self, channel_id: str, id: int) -> bool:
        if not self.get(channel_id, id):
            return False
        db.execute("DELETE FROM timers WHERE id = ? AND channel_id = ?", (int(id), str(channel_id)))
        cache = self._all()
        with self._lock:
            cache.pop(int(id), None)
        return True

    def forget(self) -> None:
        with self._lock:
            self._cache = None


timers = Timers()
