# -*- coding: utf-8 -*-
"""O presente do jogo PetPat (petpat.braybotinho.com.br): um bichinho visita o chat, e quem conversa enquanto ele está ganha uma visita no jogo.

No fim, o bot diz ao programa das contas do jogo (`server/account.py`, no mesmo servidor) o número na Twitch de quem
conversou. O jogo só guarda o de quem já entrou nele com a Twitch. Os bichinhos de `data/petpat.json` saem do jogo
(`tools/bichinhos-do-bot.ts`).

No `%pescar`, quem escolhe o peixe do dia é o mesmo programa, que o entrega no jogo; o bot só conta no chat.
"""
from __future__ import annotations

import asyncio
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from aiohttp import ClientError, ClientSession, ClientTimeout

from braybotinho import logger
from braybotinho.ext.database import db
from braybotinho.ext.i18n import DEFAULT, current_language, tr
from braybotinho.utils.bots import KNOWN_BOTS
from braybotinho.utils.convert import json_to_dict

__all__ = ("ENOUGH", "MINUTES", "SITE", "arrive", "chat_day", "fish", "forget", "hear", "stay", "visited", "visitor_of", "waiting")

MINUTES = 10  # quanto dura a visita
ENOUGH = 3  # pessoas conversando para o presente sair
LATE = 300  # segundos; se o bot voltar depois disso, entrega o presente sem falar no chat
SITE = "petpat.braybotinho.com.br"
GIFTS = "http://127.0.0.1:4392/presentes"  # só existe dentro do servidor
FISHING = "http://127.0.0.1:4392/pescada"
RETRY = (60, 600, 3600, 6 * 3600)  # segundos até tentar de novo, se o programa das contas não responder
NO_ANSWER = (ClientError, asyncio.TimeoutError, KeyError, ValueError, TypeError)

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


# canal -> quem já conversou na visita que está acontecendo (o banco guarda o mesmo, para o bot poder reiniciar)
_open: dict[str, set[str]] = {}
_tasks: set[asyncio.Task] = set()


def arrive(channel_id: str, user_id: str, day: str) -> Optional[float]:
    """Começa a visita do dia, já com quem chamou; devolve até quando ela vai, ou None se o canal já teve a de hoje."""
    channel_id, user_id, until = str(channel_id), str(user_id), time.time() + MINUTES * 60
    _tidy(day)
    with db.transaction() as conn:
        if channel_id in _open or not conn.execute(
            "INSERT OR IGNORE INTO petpat_visits (day, channel_id, until) VALUES (?, ?, ?)", (day, channel_id, until)
        ).rowcount:
            return None
        conn.execute("INSERT OR IGNORE INTO petpat_people (day, channel_id, user_id) VALUES (?, ?, ?)", (day, channel_id, user_id))
        _open[channel_id] = {user_id}
    return until


def _tidy(day: str) -> None:
    """Apaga as visitas antigas. A de ontem fica: pode ter começado perto da meia-noite e ainda estar acontecendo."""
    old = (datetime.fromisoformat(day) - timedelta(days=1)).date().isoformat()
    with db.transaction() as conn:
        for table in ("petpat_visits", "petpat_people"):
            conn.execute(f"DELETE FROM {table} WHERE day < ?", (old,))


def visited(channel_id: str) -> bool:
    """Se há um visitante neste canal agora."""
    return str(channel_id) in _open


async def hear(channel_id: str, user_id: str, name: str) -> None:
    """Alguém falou no chat. Só vai ao banco na primeira vez de cada pessoa em cada visita."""
    people, user_id = _open.get(str(channel_id)), str(user_id)
    if people is None or user_id in people or (name or "").lower() in KNOWN_BOTS:
        return
    people.add(user_id)
    await asyncio.to_thread(_write_down, str(channel_id), user_id)


def _write_down(channel_id: str, user_id: str) -> None:
    db.execute(
        "INSERT OR IGNORE INTO petpat_people (day, channel_id, user_id) "
        "SELECT day, channel_id, ? FROM petpat_visits WHERE channel_id = ? AND ended = 0",
        (user_id, channel_id),
    )


def stay(bot: Any, channel_id: str, day: str, until: float) -> asyncio.Task:
    """Espera a visita acabar, sem segurar quem chamou."""
    task = asyncio.create_task(_leave(bot, str(channel_id), day, until))
    _tasks.add(task)  # sem isto o Python pode jogar fora uma tarefa no meio
    task.add_done_callback(_tasks.discard)
    return task


def waiting(bot: Any) -> list[asyncio.Task]:
    """Ao ligar: continua as visitas que estavam acontecendo quando o bot parou."""
    _tidy(chat_day())
    tasks = []
    for row in db.execute("SELECT day, channel_id, until FROM petpat_visits WHERE ended = 0").fetchall():
        people = db.execute("SELECT user_id FROM petpat_people WHERE day = ? AND channel_id = ?", (row["day"], row["channel_id"])).fetchall()
        _open[row["channel_id"]] = {person["user_id"] for person in people}
        tasks.append(stay(bot, row["channel_id"], row["day"], row["until"]))
    if _days_owed():  # o jogo não respondia quando o bot parou
        _try_later()
    return tasks


def forget() -> None:
    """Ao desligar: para de esperar. O banco sabe das visitas, e `waiting` continua daqui."""
    for task in list(_tasks):
        task.cancel()
    _open.clear()


async def _leave(bot: Any, channel_id: str, day: str, until: float) -> None:
    await asyncio.sleep(max(0.0, until - time.time()))
    channel = next((one for one in bot.channels.values() if str(one.id) == channel_id), None)
    if channel:
        bot.use_channel_language(channel.name)
    _open.pop(channel_id, None)
    people = await asyncio.to_thread(_end, channel_id, day)
    visitor = visitor_of(day)
    if len(people) < ENOUGH:
        text = tr("{visitor} foi embora, porque o chat estava quieto 🐾 Quando tiver mais gente, é só chamar de novo", visitor=visitor)
    else:
        winners = await _give(day, people)
        if winners is None:
            text = tr("{visitor} foi embora feliz! 🎁 A visita no PetPat chega sozinha para quem conversou e já entrou com a Twitch em {site}", visitor=visitor, site=SITE)
        elif winners == 0:
            text = tr("{visitor} foi embora feliz! 🐾 Para ganhar uma visita no jogo PetPat na próxima vez, entre com a Twitch em {site}", visitor=visitor, site=SITE)
        elif winners == 1:
            text = tr("{visitor} foi embora feliz! 🎁 1 pessoa ganhou uma visita no PetPat. Para ganhar na próxima vez, entre com a Twitch em {site}", visitor=visitor, site=SITE)
        else:
            text = tr("{visitor} foi embora feliz! 🎁 {count} pessoas ganharam uma visita no PetPat. Para ganhar na próxima vez, entre com a Twitch em {site}", visitor=visitor, count=winners, site=SITE)
    if not channel or not channel.online or time.time() - until > LATE:
        return
    try:
        await bot.send_to(channel.name, text)
    except Exception as error:
        logger.warning(f"o fim da visita do PetPat não saiu em {channel.name}: {error}")


def _end(channel_id: str, day: str) -> list[str]:
    """Fecha a visita e devolve quem conversou. Com pouca gente ela é esquecida, para o canal poder chamar outra no dia."""
    with db.transaction() as conn:
        rows = conn.execute("SELECT user_id FROM petpat_people WHERE day = ? AND channel_id = ? ORDER BY user_id", (day, channel_id)).fetchall()
        if len(rows) >= ENOUGH:
            conn.execute("UPDATE petpat_visits SET ended = 1 WHERE day = ? AND channel_id = ?", (day, channel_id))
        else:
            for table in ("petpat_visits", "petpat_people"):
                conn.execute(f"DELETE FROM {table} WHERE day = ? AND channel_id = ?", (day, channel_id))
    return [row["user_id"] for row in rows]


def _unsent(day: str) -> list[str]:
    """Quem conversou neste dia em uma visita que já acabou e ainda não foi dito ao jogo."""
    rows = db.execute(
        "SELECT DISTINCT user_id FROM petpat_people JOIN petpat_visits USING (day, channel_id) WHERE day = ? AND ended = 1 ORDER BY user_id",
        (day,),
    ).fetchall()
    return [row["user_id"] for row in rows]


def _days_owed() -> list[str]:
    return [row["day"] for row in db.execute("SELECT DISTINCT day FROM petpat_people JOIN petpat_visits USING (day, channel_id) WHERE ended = 1 ORDER BY day").fetchall()]


def _erase(day: str, users: list[str]) -> None:
    """O jogo já sabe: o bot não guarda mais quem conversou. Só das visitas que acabaram; a pessoa pode estar em outra agora."""
    with db.transaction() as conn:
        conn.executemany(
            "DELETE FROM petpat_people WHERE day = ? AND user_id = ? AND channel_id IN (SELECT channel_id FROM petpat_visits WHERE day = ? AND ended = 1)",
            [(day, user, day) for user in users],
        )


async def _tell(day: str, users: list[str]) -> set[str]:
    """Pode repetir: o jogo conta um presente por pessoa e dia. Devolve quem já entrou no jogo com a Twitch."""
    async with ClientSession(timeout=ClientTimeout(total=3), raise_for_status=True) as session:
        async with session.post(GIFTS, json={"day": day, "to": users}) as response:
            known = (await response.json())["known"]
    await asyncio.to_thread(_erase, day, users)
    return set(known)


async def _give(day: str, people: list[str]) -> Optional[int]:
    """Avisa o jogo de todos os presentes que faltam. Devolve quantas destas pessoas têm conta lá, ou None sem resposta."""
    try:
        return len(set(people) & await _tell(day, await asyncio.to_thread(_unsent, day)))
    except NO_ANSWER:
        _try_later()
        return None


async def fish(day: str, user_id: str) -> Optional[dict]:
    """O peixe do dia desta pessoa, sempre o mesmo: {"known", "again", "rarity", "pt", "en"}. Só {"known": False} para quem
    não entrou no jogo com a Twitch, e None sem resposta."""
    try:
        async with ClientSession(timeout=ClientTimeout(total=3), raise_for_status=True) as session:
            async with session.post(FISHING, json={"day": day, "who": str(user_id)}) as response:
                caught = await response.json()
        return caught if not caught["known"] or (caught[DEFAULT] and caught["rarity"]) else None
    except NO_ANSWER:
        return None


_later: Optional[asyncio.Task] = None


def _try_later() -> None:
    global _later
    if _later is None or _later.done():
        _later = asyncio.create_task(_keep_trying())


async def _keep_trying() -> None:
    for seconds in RETRY:
        await asyncio.sleep(seconds)
        try:
            for day in await asyncio.to_thread(_days_owed):
                await _tell(day, await asyncio.to_thread(_unsent, day))
            return
        except NO_ANSWER:
            continue
    logger.warning("o jogo PetPat não respondeu: os presentes que faltavam foram esquecidos")
    for day in await asyncio.to_thread(_days_owed):
        await asyncio.to_thread(_erase, day, await asyncio.to_thread(_unsent, day))
