# -*- coding: utf-8 -*-
"""A evolução de cada pessoa, para o gráfico do perfil no site.

Os comandos por dia já estão em `fan_uses`. A aura e o XP da dungeon são saldos: `profile_history` guarda como cada um
terminou o dia, só nos dias em que mudou.
"""
from __future__ import annotations

from datetime import date, timedelta

from braybotinho.ext.database import db

KEEP_DAYS = 400


def snapshot(day: str) -> int:
    """Guarda em `day` os saldos de quem mudou desde a última vez; devolve quantas pessoas."""
    last = {
        row["user_id"]: (row["aura"], row["xp"])
        for row in db.fetchall(
            "SELECT h.user_id, h.aura, h.xp FROM profile_history h "
            "JOIN (SELECT user_id, MAX(day) AS day FROM profile_history GROUP BY user_id) m ON m.user_id = h.user_id AND m.day = h.day"
        )
    }
    current = {row["user_id"]: [row["total"], None] for row in db.fetchall("SELECT user_id, total FROM aura")}
    for row in db.fetchall("SELECT user_id, experience FROM dungeons"):
        current.setdefault(row["user_id"], [None, None])[1] = row["experience"]
    changed = [(user_id, day, aura, xp) for user_id, (aura, xp) in current.items() if last.get(user_id) != (aura, xp)]
    if changed:
        with db.transaction() as conn:
            conn.executemany(
                "INSERT INTO profile_history (user_id, day, aura, xp) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(user_id, day) DO UPDATE SET aura = excluded.aura, xp = excluded.xp", changed)
    db.execute("DELETE FROM profile_history WHERE day < ?", ((date.fromisoformat(day) - timedelta(days=KEEP_DAYS)).isoformat(),))
    return len(changed)


def series(user_id: str, today: str, days: int = 30) -> dict:
    """{"dias": [...], "comandos": [...], "aura": [...], "xp": [...]}; None nos saldos de antes de o bot começar a guardar."""
    user_id = str(user_id)
    last = date.fromisoformat(today)
    calendar = [(last - timedelta(days=i)).isoformat() for i in range(days - 1, -1, -1)]
    uses = {row["day"]: row["n"] for row in db.fetchall(
        "SELECT day, SUM(count) AS n FROM fan_uses WHERE user_id = ? AND day >= ? GROUP BY day", (user_id, calendar[0]))}
    saved = {row["day"]: row for row in db.fetchall("SELECT day, aura, xp FROM profile_history WHERE user_id = ?", (user_id,))}
    before = max((day for day in saved if day < calendar[0]), default=None)
    aura, xp = (saved[before]["aura"], saved[before]["xp"]) if before else (None, None)
    result = {"dias": calendar, "comandos": [uses.get(day, 0) for day in calendar], "aura": [], "xp": []}
    for day in calendar:
        if day in saved:
            aura, xp = saved[day]["aura"], saved[day]["xp"]
        result["aura"].append(aura)
        result["xp"].append(xp)
    return result
