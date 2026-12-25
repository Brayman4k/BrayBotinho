# -*- coding: utf-8 -*-
"""O presente do jogo PetPat (petpat.braybotinho.com.br): o chat faz carinho no visitante do dia e ganha um código.

O jogo faz a mesma conta do código em `src/game/chat.ts`, sem falar com o bot. Quem mudar um lado muda o outro, e os
códigos dos dois testes. Os bichinhos de `data/petpat.json` saem do jogo (`tools/bichinhos-do-bot.ts`).
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from braybotinho.ext.database import db
from braybotinho.ext.i18n import DEFAULT, current_language
from braybotinho.utils.convert import json_to_dict

__all__ = ("GOAL", "PATS_A_DAY", "SITE", "chat_day", "code_of", "pat", "visitor_of")

GOAL = 15  # carinhos no canal para o código aparecer
PATS_A_DAY = 3  # por pessoa em cada canal
SITE = "petpat.braybotinho.com.br"

WORDS = (
    "GATO", "PATA", "PANDA", "LHAMA", "COELHO", "RAPOSA", "PATO", "LONTRA", "SAPO", "TUCANO", "OVELHA", "PINGUIM",
    "FOCA", "CORUJA", "KOALA", "TIGRE", "ZEBRA", "GIRAFA", "CAMELO", "POLVO", "VACA", "PORCO", "GALINHA", "ESQUILO",
)
BRASILIA = timezone(timedelta(hours=-3))  # fixo, como no jogo: não segue o fuso da configuração do bot
VISITORS: list[dict] = json_to_dict("braybotinho//data//petpat.json")


def chat_day() -> str:
    return datetime.now(BRASILIA).date().isoformat()


def _hash(text: str) -> int:
    """FNV-1a de 32 bits."""
    value = 0x811C9DC5
    for byte in text.encode("ascii"):
        value = ((value ^ byte) * 0x01000193) & 0xFFFFFFFF
    return value


def code_of(day: str) -> str:
    return f"{WORDS[_hash(f'petpat:word:{day}') % len(WORDS)]}-{1000 + _hash(f'petpat:number:{day}') % 9000}"


def visitor_of(day: str) -> str:
    """O visitante do dia, igual em todos os canais, com o artigo: "a Capivara (Clássica)"."""
    names = VISITORS[_hash(f"petpat:visitor:{day}") % len(VISITORS)]
    return names.get(current_language()) or names[DEFAULT]


def pat(channel_id: str, user_id: str, day: str) -> tuple[bool, int]:
    """Conta um carinho; devolve (se contou, quantos o canal tem no dia). Não conta depois da meta nem do limite da pessoa."""
    channel_id, user_id = str(channel_id), str(user_id)
    with db.transaction() as conn:
        conn.execute("DELETE FROM petpat_pats WHERE day < ?", (day,))
        rows = conn.execute("SELECT user_id, count FROM petpat_pats WHERE day = ? AND channel_id = ?", (day, channel_id)).fetchall()
        total = sum(row["count"] for row in rows)
        mine = next((row["count"] for row in rows if row["user_id"] == user_id), 0)
        if total >= GOAL or mine >= PATS_A_DAY:
            return False, total
        conn.execute(
            "INSERT INTO petpat_pats (day, channel_id, user_id, count) VALUES (?, ?, ?, 1) "
            "ON CONFLICT(day, channel_id, user_id) DO UPDATE SET count = count + 1",
            (day, channel_id, user_id),
        )
    return True, total + 1
