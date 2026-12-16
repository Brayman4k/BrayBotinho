# -*- coding: utf-8 -*-
"""Loja de cookies (%loja e %comprar): centímetros a mais ou a menos no %penis, %biceps e %boga.

A medida de cada um continua saindo do nome (sempre a mesma); a loja só guarda quanto a pessoa
comprou (`size_bonus`), e isso é somado à medida no chat e nos rankings.
"""
from __future__ import annotations

from dataclasses import dataclass

from braybotinho.ext.database import db

PRICE_PER_CM = 100  # cookies por centímetro


@dataclass(frozen=True)
class Item:
    kind: str  # o comando que a compra muda
    delta: int  # +1 aumenta, -1 diminui
    label: str
    minimum: int  # a medida final nunca passa desses limites
    maximum: int


ITEMS = {
    "penis+": Item("penis", +1, "aumentar 1cm de %penis", 1, 40),
    "penis-": Item("penis", -1, "diminuir 1cm de %penis", 1, 40),
    "biceps+": Item("biceps", +1, "aumentar 1cm de %biceps", 15, 70),
    "biceps-": Item("biceps", -1, "diminuir 1cm de %biceps", 15, 70),
    "boga+": Item("boga", +1, "aumentar 1cm de %boga", 1, 20),
    "boga-": Item("boga", -1, "diminuir 1cm de %boga", 1, 20),
}

KIND_NAMES = {"penis": "penis", "pênis": "penis", "pinto": "penis", "pau": "penis",
              "biceps": "biceps", "bíceps": "biceps", "braco": "biceps", "braço": "biceps",
              "boga": "boga", "toba": "boga"}
MORE = {"+", "mais", "aumentar", "aumenta", "aumento", "maior"}
LESS = {"-", "menos", "diminuir", "diminui", "reduzir", "reduz", "menor"}


def parse(text: str) -> tuple[str, int] | None:
    """("penis+", 3) a partir de "penis+ 3", "+penis", "aumentar penis 3", "diminuir 2 boga" etc."""
    words = text.lower().replace("+", " + ").replace("-", " - ").split()
    kind = direction = None
    amount = 1
    for word in words:
        word = word.removesuffix("cm") if word[:-2].isdigit() else word  # "2cm"
        if word in KIND_NAMES:
            kind = KIND_NAMES[word]
        elif word in MORE:
            direction = "+"
        elif word in LESS:
            direction = "-"
        elif word.isdigit():
            amount = int(word)
        elif word not in ("de", "do", "da", "o", "a", "cm"):
            return None
    if not kind or not direction or not 1 <= amount <= 100:
        return None
    key = f"{kind}{direction}"
    return (key, amount) if key in ITEMS else None


def bonus(user_id: str, kind: str) -> int:
    row = db.fetchone("SELECT cm FROM size_bonus WHERE user_id = ? AND kind = ?", (str(user_id), kind))
    return row["cm"] if row else 0


def bonus_by_name(kind: str, name: str) -> int:
    row = db.fetchone(
        "SELECT b.cm FROM size_bonus b JOIN users u ON u.id = b.user_id WHERE b.kind = ? AND u.name = ?", (kind, name)
    )
    return row["cm"] if row else 0


def bonuses(kind: str) -> dict[str, int]:
    """{nome: cm comprados} de todo mundo que comprou algo de `kind`, para os rankings."""
    rows = db.fetchall(
        "SELECT u.name, b.cm FROM size_bonus b JOIN users u ON u.id = b.user_id WHERE b.kind = ? AND b.cm != 0", (kind,)
    )
    return {row["name"]: row["cm"] for row in rows}


def add(user_id: str, kind: str, cm: int) -> None:
    db.execute(
        "INSERT INTO size_bonus (user_id, kind, cm) VALUES (?, ?, ?) "
        "ON CONFLICT(user_id, kind) DO UPDATE SET cm = cm + excluded.cm",
        (str(user_id), kind, cm),
    )
