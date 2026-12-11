# -*- coding: utf-8 -*-
"""Sugestões do %suggest e bugs do %bug. Só o dono do bot vê a lista, no painel do site."""
from __future__ import annotations

from braybotinho.ext.database import db, to_db_datetime
from braybotinho.models.mixins import utcnow

__all__ = ("add_suggestion", "list_suggestions", "mark_suggestion")

MAX_LENGTH = 450


def add_suggestion(*, user_id: str, name: str, channel: str, content: str, kind: str = "sugestao") -> int:
    cursor = db.execute(
        "INSERT INTO suggestions (kind, user_id, name, channel, content, created_on) VALUES (?, ?, ?, ?, ?, ?)",
        (kind, str(user_id), name, channel, content.strip()[:MAX_LENGTH], to_db_datetime(utcnow())),
    )
    return cursor.lastrowid


def list_suggestions(*, include_read: bool = False, limit: int = 200) -> list[dict]:
    where = "" if include_read else "WHERE read = 0"
    rows = db.fetchall(f"SELECT * FROM suggestions {where} ORDER BY id DESC LIMIT ?", (limit,))
    return [
        {"id": row["id"], "tipo": row["kind"], "nome": row["name"], "canal": row["channel"], "texto": row["content"],
         "lida": bool(row["read"]), "quando": row["created_on"]}
        for row in rows
    ]


def mark_suggestion(id: int, read: bool) -> bool:
    return db.execute("UPDATE suggestions SET read = ? WHERE id = ?", (int(read), int(id))).rowcount > 0
