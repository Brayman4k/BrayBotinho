# -*- coding: utf-8 -*-
"""Quantas vezes cada comando foi usado em cada canal, por dia (no fuso do bot).

Serve ao limite diário que o streamer define no painel e, mais tarde, às estatísticas do canal. A contagem fica
em memória e vai para o banco em lote, junto com a atividade do chat (ver `BrayBotinho.flush_activity_routine`).
"""
from __future__ import annotations

import threading
from datetime import datetime
from zoneinfo import ZoneInfo

from braybotinho.ext.config import config
from braybotinho.ext.database import db

__all__ = ("CommandUsage", "usage")


class CommandUsage:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._day = ""
        self._counts: dict[tuple[str, str], int] = {}  # (canal, comando) -> usos de hoje
        self._pending: dict[tuple[str, str, str], int] = {}  # (canal, comando, dia) -> usos ainda não gravados

    @staticmethod
    def today() -> str:
        return datetime.now(ZoneInfo(config.timezone)).date().isoformat()

    def _roll(self) -> None:
        """Na virada do dia (ou na primeira vez), recomeça a contagem com o que o banco já tem de hoje."""
        day = self.today()
        if day == self._day:
            return
        rows = db.fetchall("SELECT channel_id, command, count FROM command_usage WHERE day = ?", (day,))
        counts = {(row["channel_id"], row["command"]): row["count"] for row in rows}
        for (channel_id, command, pending_day), amount in self._pending.items():
            if pending_day == day:
                counts[(channel_id, command)] = counts.get((channel_id, command), 0) + amount
        self._day, self._counts = day, counts

    def count(self, channel_id: str, command: str) -> int:
        with self._lock:
            self._roll()
            return self._counts.get((str(channel_id), command), 0)

    def today_counts(self, channel_id: str) -> dict[str, int]:
        with self._lock:
            self._roll()
            return {command: n for (channel, command), n in self._counts.items() if channel == str(channel_id)}

    def record(self, channel_id: str, command: str) -> None:
        with self._lock:
            self._roll()
            key = (str(channel_id), command)
            self._counts[key] = self._counts.get(key, 0) + 1
            pending = (key[0], command, self._day)
            self._pending[pending] = self._pending.get(pending, 0) + 1

    def flush(self) -> None:
        with self._lock:
            pending, self._pending = self._pending, {}
        if not pending:
            return
        try:
            with db.transaction() as conn:
                conn.executemany(
                    "INSERT INTO command_usage (channel_id, command, day, count) VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(channel_id, command, day) DO UPDATE SET count = count + excluded.count",
                    [(channel, command, day, amount) for (channel, command, day), amount in pending.items()],
                )
        except Exception:
            with self._lock:  # tenta de novo no próximo lote
                for key, amount in pending.items():
                    self._pending[key] = self._pending.get(key, 0) + amount
            raise


usage = CommandUsage()
