# -*- coding: utf-8 -*-
"""Cobranças Pix da página /apoiar: quem pediu, o valor, os cookies de presente e se já foram dados.

Cada real vira COOKIES_PER_REAL cookies. O crédito é feito uma vez só por cobrança (`credit`), mesmo que o aviso
do Mercado Pago chegue repetido e a página também confira o pagamento.
"""
from __future__ import annotations

import secrets
from typing import Optional

from braybotinho.ext.database import db, to_db_datetime as to_dt
from braybotinho.models.mixins import utcnow

COOKIES_PER_REAL = 10
MIN_CENTS = 100  # R$ 1
MAX_CENTS = 50000  # R$ 500
MAX_OPEN_PER_HOUR = 5  # cobranças por pessoa por hora, para ninguém encher o Mercado Pago de pedidos


def cookies_for(cents: int) -> int:
    return cents * COOKIES_PER_REAL // 100


def create(user_id: str, login: str, cents: int) -> str:
    ref = f"apoio-{secrets.token_hex(12)}"
    db.execute(
        "INSERT INTO pix_payments (ref, user_id, login, cents, cookies, created_on) VALUES (?, ?, ?, ?, ?, ?)",
        (ref, str(user_id), login, cents, cookies_for(cents), to_dt(utcnow())),
    )
    return ref


def set_mp_id(ref: str, mp_id: str) -> None:
    db.execute("UPDATE pix_payments SET mp_id = ? WHERE ref = ?", (mp_id, ref))


def forget(ref: str) -> None:
    """Apaga uma cobrança que o Mercado Pago não chegou a criar."""
    db.execute("DELETE FROM pix_payments WHERE ref = ? AND mp_id IS NULL", (ref,))


def get(ref: str) -> Optional[dict]:
    row = db.fetchone("SELECT * FROM pix_payments WHERE ref = ?", (ref,))
    return dict(row) if row else None


def recent_count(user_id: str, since_iso: str) -> int:
    row = db.fetchone("SELECT COUNT(*) AS n FROM pix_payments WHERE user_id = ? AND created_on >= ?", (str(user_id), since_iso))
    return row["n"]


def set_status(ref: str, status: str) -> None:
    db.execute("UPDATE pix_payments SET status = ? WHERE ref = ? AND credited_on IS NULL", (status, ref))


def mark_credited(ref: str) -> bool:
    """Marca como paga e creditada. True só para quem marcou primeiro: é isso que impede crédito em dobro."""
    cursor = db.execute(
        "UPDATE pix_payments SET status = 'approved', credited_on = ? WHERE ref = ? AND credited_on IS NULL",
        (to_dt(utcnow()), ref),
    )
    return cursor.rowcount == 1
