# -*- coding: utf-8 -*-
"""Fotos das estatísticas do Dead by Daylight de cada perfil da Steam, para o %dbd hoje e o %dbd semana.

Uma foto nova só é guardada quando algum número muda. O começo de um período (meia-noite, segunda-feira) é a
última foto anterior a ele; se o bot só começou a acompanhar o perfil depois, é a primeira foto do período.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Optional

from braybotinho.ext.database import db, from_db_datetime as from_dt, to_db_datetime as to_dt
from braybotinho.models.mixins import utcnow

KEEP_DAYS = 15


def latest(steam_id: str) -> Optional[tuple[datetime, dict]]:
    row = db.fetchone("SELECT taken_on, stats FROM dbd_snapshots WHERE steam_id = ? ORDER BY taken_on DESC LIMIT 1", (steam_id,))
    return (from_dt(row["taken_on"]), json.loads(row["stats"])) if row else None


def save(steam_id: str, stats: dict, now: Optional[datetime] = None) -> bool:
    """Guarda a foto se ela for diferente da última; devolve se guardou."""
    last = latest(steam_id)
    if last and last[1] == stats:
        return False
    now = now or utcnow()
    db.execute("INSERT OR REPLACE INTO dbd_snapshots (steam_id, taken_on, stats) VALUES (?, ?, ?)",
               (steam_id, to_dt(now), json.dumps(stats, sort_keys=True)))
    prune(steam_id, now)
    return True


def baseline(steam_id: str, start: datetime) -> Optional[tuple[datetime, dict, bool]]:
    """(quando, números, completo) no começo do período: completo=False se o bot começou a acompanhar depois."""
    row = db.fetchone("SELECT taken_on, stats FROM dbd_snapshots WHERE steam_id = ? AND taken_on < ? ORDER BY taken_on DESC LIMIT 1",
                      (steam_id, to_dt(start)))
    if row:
        return from_dt(row["taken_on"]), json.loads(row["stats"]), True
    row = db.fetchone("SELECT taken_on, stats FROM dbd_snapshots WHERE steam_id = ? AND taken_on >= ? ORDER BY taken_on LIMIT 1",
                      (steam_id, to_dt(start)))
    return (from_dt(row["taken_on"]), json.loads(row["stats"]), False) if row else None


def prune(steam_id: str, now: datetime) -> None:
    """Apaga as fotos com mais de KEEP_DAYS dias, menos a última antes disso (o começo de um período longo)."""
    cutoff = to_dt(now - timedelta(days=KEEP_DAYS))
    db.execute(
        """DELETE FROM dbd_snapshots WHERE steam_id = ? AND taken_on < ? AND taken_on <> (
               SELECT MAX(taken_on) FROM dbd_snapshots WHERE steam_id = ? AND taken_on < ?)""",
        (steam_id, cutoff, steam_id, cutoff),
    )


def tracked() -> list[str]:
    return [row["steam_id"] for row in db.fetchall("SELECT DISTINCT steam_id FROM dbd_snapshots")]
