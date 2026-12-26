# -*- coding: utf-8 -*-
"""O presente do jogo PetPat (petpat.braybotinho.com.br): o chat faz carinho no visitante do dia, e quem fez ganha uma visita.

O bot diz ao programa das contas do jogo (`server/account.py`, no mesmo servidor) o número na Twitch de cada pessoa. O
jogo entrega sozinho a quem entrou com a Twitch. Os bichinhos de `data/petpat.json` saem do jogo (`tools/bichinhos-do-bot.ts`).
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Optional

from aiohttp import ClientError, ClientSession, ClientTimeout

from braybotinho.ext.database import db
from braybotinho.ext.i18n import DEFAULT, current_language
from braybotinho.utils.convert import json_to_dict

__all__ = ("GOAL", "PATS_A_DAY", "SITE", "chat_day", "give", "pat", "visitor_of")

GOAL = 15  # carinhos no canal para o presente sair
PATS_A_DAY = 3  # por pessoa em cada canal
SITE = "petpat.braybotinho.com.br"
GIFTS = "http://127.0.0.1:4392/presentes"  # só existe dentro do servidor
RETRY = (60, 600, 3600)  # segundos até tentar de novo, se o programa das contas não responder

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


def visitor_of(day: str) -> str:
    """O visitante do dia, igual em todos os canais, com o artigo: "a Capivara (Clássica)"."""
    names = VISITORS[_hash(f"petpat:visitor:{day}") % len(VISITORS)]
    return names.get(current_language()) or names[DEFAULT]


def pat(channel_id: str, user_id: str, day: str) -> tuple[bool, int]:
    """Conta um carinho; devolve (se contou, quantos o canal tem no dia). Depois da meta, só conta o primeiro de cada pessoa."""
    channel_id, user_id = str(channel_id), str(user_id)
    with db.transaction() as conn:
        conn.execute("DELETE FROM petpat_pats WHERE day < ?", (day,))
        rows = conn.execute("SELECT user_id, count FROM petpat_pats WHERE day = ? AND channel_id = ?", (day, channel_id)).fetchall()
        total = sum(row["count"] for row in rows)
        mine = next((row["count"] for row in rows if row["user_id"] == user_id), 0)
        if mine >= PATS_A_DAY or (mine and total >= GOAL):
            return False, total
        conn.execute(
            "INSERT INTO petpat_pats (day, channel_id, user_id, count) VALUES (?, ?, ?, 1) "
            "ON CONFLICT(day, channel_id, user_id) DO UPDATE SET count = count + 1",
            (day, channel_id, user_id),
        )
    return True, total + 1


def _unsent(day: str) -> list[str]:
    """Quem fez carinho hoje em um canal que chegou à meta e ainda não foi dito ao jogo."""
    rows = db.execute(
        "SELECT DISTINCT user_id FROM petpat_pats WHERE day = ? AND sent = 0 AND channel_id IN "
        "(SELECT channel_id FROM petpat_pats WHERE day = ? GROUP BY channel_id HAVING SUM(count) >= ?)",
        (day, day, GOAL),
    ).fetchall()
    return [row["user_id"] for row in rows]


def _sent(day: str, users: list[str]) -> None:
    with db.transaction() as conn:
        conn.executemany("UPDATE petpat_pats SET sent = 1 WHERE day = ? AND user_id = ?", [(day, user) for user in users])


async def _tell(day: str, users: list[str]) -> set[str]:
    """Pode repetir: o jogo conta um presente por pessoa e dia. Devolve quem já entrou no jogo com a Twitch."""
    async with ClientSession(timeout=ClientTimeout(total=3), raise_for_status=True) as session:
        async with session.post(GIFTS, json={"day": day, "to": users}) as response:
            known = (await response.json())["known"]
    await asyncio.to_thread(_sent, day, users)
    return set(known)


async def give(user_id: str, day: str) -> Optional[bool]:
    """Avisa o jogo de todos os presentes que faltam. Devolve se esta pessoa já entrou lá com a Twitch, ou None sem resposta."""
    user_id = str(user_id)
    try:
        return user_id in await _tell(day, sorted({user_id, *await asyncio.to_thread(_unsent, day)}))
    except (ClientError, asyncio.TimeoutError, KeyError, ValueError, TypeError):
        _try_later(day)
        return None


_later: Optional[asyncio.Task] = None


def _try_later(day: str) -> None:
    global _later
    if _later is None or _later.done():
        _later = asyncio.create_task(_keep_trying(day))


async def _keep_trying(day: str) -> None:
    for seconds in RETRY:
        await asyncio.sleep(seconds)
        users = await asyncio.to_thread(_unsent, day)
        if not users:
            return
        try:
            await _tell(day, users)
            return
        except (ClientError, asyncio.TimeoutError, KeyError, ValueError, TypeError):
            continue
