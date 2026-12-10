# -*- coding: utf-8 -*-
"""Apoios ao bot, registrados à mão pelo dono (%addapoio), para o ranking de apoiadores do site."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo

from braybotinho import config
from braybotinho.ext.database import db, to_db_datetime as to_dt
from braybotinho.models.mixins import utcnow

PERIODS = ("mensal", "anual", "geral")


def parse_reais(text: str) -> Optional[int]:
    """"10", "10,50", "R$ 1.000,00", "10.5" -> centavos; None se não for um valor positivo."""
    text = text.strip().lower().replace("r$", "").replace(" ", "")
    if not re.fullmatch(r"\d[\d.,]*", text):
        return None
    if "," in text:  # formato brasileiro: ponto separa milhar, vírgula separa centavos
        text = text.replace(".", "").replace(",", ".")
    elif text.count(".") == 1 and len(text.split(".")[1]) == 3:  # "1.000" = mil
        text = text.replace(".", "")
    try:
        cents = round(float(text) * 100)
    except ValueError:
        return None
    return cents if cents > 0 else None


def reais(cents: int) -> str:
    return f"R$ {cents / 100:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def add(name: str, cents: int) -> None:
    db.execute(
        "INSERT INTO supports (name, amount_cents, created_on) VALUES (?, ?, ?)",
        (name.lower().lstrip("@"), cents, to_dt(utcnow())),
    )


def undo_last(name: str) -> Optional[int]:
    """Apaga o último apoio registrado para `name` e devolve o valor apagado (None se não havia)."""
    row = db.fetchone("SELECT id, amount_cents FROM supports WHERE name = ? ORDER BY id DESC LIMIT 1", (name.lower().lstrip("@"),))
    if not row:
        return None
    db.execute("DELETE FROM supports WHERE id = ?", (row["id"],))
    return row["amount_cents"]


def period_start(period: str, now: Optional[datetime] = None) -> Optional[str]:
    """Início do mês ou do ano atual no fuso do bot, em UTC como no banco; None para "geral"."""
    if period == "geral":
        return None
    now = (now or datetime.now(ZoneInfo(config.timezone))).astimezone(ZoneInfo(config.timezone))
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if period == "anual":
        start = start.replace(month=1)
    return to_dt(start.astimezone(ZoneInfo("UTC")))


def top(period: str = "mensal", limit: int = 1000, now: Optional[datetime] = None) -> list[str]:
    """Os apoiadores do período, de quem deu mais para quem deu menos (só os nomes)."""
    start = period_start(period, now)
    where, params = ("WHERE created_on >= ?", (start,)) if start else ("", ())
    rows = db.fetchall(
        f"SELECT name, SUM(amount_cents) AS total FROM supports {where} GROUP BY name ORDER BY total DESC, name LIMIT ?",
        (*params, limit),
    )
    return [row["name"] for row in rows]


def total(name: str) -> int:
    row = db.fetchone("SELECT COALESCE(SUM(amount_cents), 0) AS total FROM supports WHERE name = ?", (name.lower().lstrip("@"),))
    return row["total"]
