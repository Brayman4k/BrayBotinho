# -*- coding: utf-8 -*-
"""Lembretes com hora marcada (`remind ... in/on/at`). Antes ficavam num sorted set do Redis."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from braybotinho.ext.database import db, from_db_datetime as from_dt, to_db_datetime as to_dt
from braybotinho.models.mixins import utcnow


@dataclass(eq=False)
class ScheduledReminder:
    to_user_id: str
    from_user_id: str
    message: str
    remind_at: datetime
    created_on: datetime = field(default_factory=utcnow)
    id: int = None

    @classmethod
    def add(cls, *, to_user_id: str, from_user_id: str, message: str, remind_at: datetime) -> ScheduledReminder:
        reminder = cls(to_user_id=str(to_user_id), from_user_id=str(from_user_id), message=message, remind_at=remind_at)
        cursor = db.execute(
            "INSERT INTO scheduled_reminders (to_user_id, from_user_id, message, remind_at, created_on) VALUES (?, ?, ?, ?, ?)",
            (reminder.to_user_id, reminder.from_user_id, reminder.message, to_dt(reminder.remind_at), to_dt(reminder.created_on)),
        )
        reminder.id = cursor.lastrowid
        return reminder

    @classmethod
    def all(cls) -> list[ScheduledReminder]:
        """Todos os lembretes, do mais próximo ao mais distante (como o `zrange` do Redis)."""
        return [
            cls(
                id=row["id"],
                to_user_id=row["to_user_id"],
                from_user_id=row["from_user_id"],
                message=row["message"],
                remind_at=from_dt(row["remind_at"]),
                created_on=from_dt(row["created_on"]),
            )
            for row in db.fetchall("SELECT * FROM scheduled_reminders ORDER BY remind_at, id")
        ]

    def delete(self) -> None:
        db.execute("DELETE FROM scheduled_reminders WHERE id = ?", (self.id,))
