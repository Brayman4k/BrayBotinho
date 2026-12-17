# -*- coding: utf-8 -*-
"""Quantas vezes cada comando foi usado em cada canal, por dia (no fuso do bot).

Serve ao limite diário que o streamer define no painel e, mais tarde, às estatísticas do canal. A contagem fica
em memória e vai para o banco em lote, junto com a atividade do chat (ver `BrayBotinho.flush_activity_routine`).
"""
from __future__ import annotations

import threading
from datetime import datetime
from zoneinfo import ZoneInfo

from braybotinho.ext.config import config
from braybotinho.ext.database import db

__all__ = ("CommandUsage", "usage", "channel_stats", "top_fans", "fan_rank")


class CommandUsage:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._day = ""
        self._counts: dict[tuple[str, str], int] = {}  # (canal, comando) -> usos de hoje
        self._pending: dict[tuple[str, str, str], int] = {}  # (canal, comando, dia) -> usos ainda não gravados
        self._messages: dict[tuple[str, str, str], list] = {}  # (canal, pessoa, dia) -> [nome, mensagens ainda não gravadas]
        self._fans: dict[tuple[str, str, str], list] = {}  # (canal, pessoa, dia) -> [nome, comandos ainda não gravados]

    @staticmethod
    def today() -> str:
        return datetime.now(ZoneInfo(config.timezone)).date().isoformat()

    def _roll(self) -> None:
        """Na virada do dia (ou na primeira vez), recomeça a contagem com o que o banco já tem de hoje."""
        day = self.today()
        if day == self._day:
            return
        rows = db.fetchall("SELECT channel_id, command, count FROM command_usage WHERE day = ?", (day,))
        counts = {(row["channel_id"], row["command"]): row["count"] for row in rows}
        for (channel_id, command, pending_day), amount in self._pending.items():
            if pending_day == day:
                counts[(channel_id, command)] = counts.get((channel_id, command), 0) + amount
        self._day, self._counts = day, counts

    def count(self, channel_id: str, command: str) -> int:
        with self._lock:
            self._roll()
            return self._counts.get((str(channel_id), command), 0)

    def today_counts(self, channel_id: str) -> dict[str, int]:
        with self._lock:
            self._roll()
            return {command: n for (channel, command), n in self._counts.items() if channel == str(channel_id)}

    def record(self, channel_id: str, command: str) -> None:
        with self._lock:
            self._roll()
            key = (str(channel_id), command)
            self._counts[key] = self._counts.get(key, 0) + 1
            pending = (key[0], command, self._day)
            self._pending[pending] = self._pending.get(pending, 0) + 1

    def record_message(self, channel_id: str, user_id: str, name: str) -> None:
        """Uma mensagem no chat (o dia é o do fuso do bot); gravada em lote no `flush`."""
        key = (str(channel_id), str(user_id), self.today())
        with self._lock:
            entry = self._messages.setdefault(key, [name, 0])
            entry[0] = name
            entry[1] += 1

    def record_fan(self, channel_id: str, user_id: str, name: str) -> None:
        """Um comando usado por alguém (para o %fãs); gravado em lote no `flush`."""
        key = (str(channel_id), str(user_id), self.today())
        with self._lock:
            entry = self._fans.setdefault(key, [name, 0])
            entry[0] = name
            entry[1] += 1

    def flush(self) -> None:
        with self._lock:
            pending, self._pending = self._pending, {}
            messages, self._messages = self._messages, {}
            fans, self._fans = self._fans, {}
        if not pending and not messages and not fans:
            return
        try:
            with db.transaction() as conn:
                conn.executemany(
                    "INSERT INTO command_usage (channel_id, command, day, count) VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(channel_id, command, day) DO UPDATE SET count = count + excluded.count",
                    [(channel, command, day, amount) for (channel, command, day), amount in pending.items()],
                )
                conn.executemany(
                    "INSERT INTO chat_messages (channel_id, user_id, day, name, count) VALUES (?, ?, ?, ?, ?) "
                    "ON CONFLICT(channel_id, user_id, day) DO UPDATE SET count = count + excluded.count, name = excluded.name",
                    [(channel, user, day, name, amount) for (channel, user, day), (name, amount) in messages.items()],
                )
                conn.executemany(
                    "INSERT INTO fan_uses (channel_id, user_id, day, name, count) VALUES (?, ?, ?, ?, ?) "
                    "ON CONFLICT(channel_id, user_id, day) DO UPDATE SET count = count + excluded.count, name = excluded.name",
                    [(channel, user, day, name, amount) for (channel, user, day), (name, amount) in fans.items()],
                )
        except Exception:
            with self._lock:  # tenta de novo no próximo lote
                for key, amount in pending.items():
                    self._pending[key] = self._pending.get(key, 0) + amount
                for key, (name, amount) in messages.items():
                    entry = self._messages.setdefault(key, [name, 0])
                    entry[1] += amount
                for key, (name, amount) in fans.items():
                    entry = self._fans.setdefault(key, [name, 0])
                    entry[1] += amount
            raise


def channel_stats(channel_id: str | None, days: int, today: str) -> dict:
    """Uso dos comandos e do chat nos últimos `days` dias (contando hoje), para o painel.

    `channel_id=None` soma todos os canais e inclui `por_canal` (só o dono do bot vê)."""
    from datetime import date, timedelta

    last = date.fromisoformat(today)
    first = (last - timedelta(days=days - 1)).isoformat()
    where, args = ("channel_id = ? AND ", (str(channel_id),)) if channel_id is not None else ("", ())
    uses = {row["day"]: row["n"] for row in db.fetchall(
        f"SELECT day, SUM(count) AS n FROM command_usage WHERE {where}day >= ? GROUP BY day", (*args, first))}
    messages = {row["day"]: row["n"] for row in db.fetchall(
        f"SELECT day, SUM(count) AS n FROM chat_messages WHERE {where}day >= ? GROUP BY day", (*args, first))}
    series = []
    for offset in range(days):
        day = (last - timedelta(days=days - 1 - offset)).isoformat()
        series.append({"dia": day, "usos": uses.get(day, 0), "mensagens": messages.get(day, 0)})
    commands = [(row["command"], row["n"]) for row in db.fetchall(
        f"SELECT command, SUM(count) AS n FROM command_usage WHERE {where}day >= ? "
        "GROUP BY command ORDER BY n DESC, command LIMIT 10", (*args, first))]
    chatters = [(row["name"], row["n"]) for row in db.fetchall(
        f"SELECT MAX(name) AS name, SUM(count) AS n FROM chat_messages WHERE {where}day >= ? "
        "GROUP BY user_id ORDER BY n DESC, name LIMIT 10", (*args, first))]
    people = db.fetchone(
        f"SELECT COUNT(DISTINCT user_id) AS n FROM chat_messages WHERE {where}day >= ?", (*args, first))["n"]
    since_where = "WHERE channel_id = ?" if channel_id is not None else ""
    since = db.fetchone(
        f"SELECT MIN(day) AS d FROM (SELECT MIN(day) AS day FROM command_usage {since_where} "
        f"UNION ALL SELECT MIN(day) FROM chat_messages {since_where})", args * 2)["d"]
    result = {
        "dias": series,
        "comandos": commands,
        "chat": chatters,
        "totais": {"usos": sum(d["usos"] for d in series), "mensagens": sum(d["mensagens"] for d in series), "pessoas": people},
        "desde": since,
    }
    if channel_id is None:
        per_channel: dict[str, dict] = {}
        for row in db.fetchall("SELECT channel_id, SUM(count) AS n FROM command_usage WHERE day >= ? GROUP BY channel_id", (first,)):
            per_channel.setdefault(row["channel_id"], {"usos": 0, "mensagens": 0})["usos"] = row["n"]
        for row in db.fetchall("SELECT channel_id, SUM(count) AS n FROM chat_messages WHERE day >= ? GROUP BY channel_id", (first,)):
            per_channel.setdefault(row["channel_id"], {"usos": 0, "mensagens": 0})["mensagens"] = row["n"]
        result["por_canal"] = per_channel
    return result


def _fan_totals(channel_id: str | None, since: str | None, exclude: tuple[str, ...]) -> tuple[str, tuple]:
    """A consulta com o total de comandos de cada pessoa (nome mais recente), já filtrada."""
    where, args = ["1 = 1"], []
    if channel_id is not None:
        where.append("channel_id = ?"); args.append(str(channel_id))
    if since:
        where.append("day >= ?"); args.append(since)
    ids = [i for i in exclude if i]
    if ids:
        where.append(f"user_id NOT IN ({', '.join('?' * len(ids))})"); args.extend(ids)
    query = (
        "SELECT user_id, SUM(count) AS n, "
        "(SELECT f2.name FROM fan_uses f2 WHERE f2.user_id = f.user_id ORDER BY f2.day DESC LIMIT 1) AS name "
        f"FROM fan_uses f WHERE {' AND '.join(where)} GROUP BY user_id"
    )
    return query, tuple(args)


def top_fans(channel_id: str | None, since: str | None, exclude: tuple[str, ...] = (), limit: int = 5) -> list[tuple[str, int]]:
    """Quem mais usou o bot: [(nome, comandos)], em todos os canais (`channel_id=None`) ou num só."""
    usage.flush()
    query, args = _fan_totals(channel_id, since, exclude)
    rows = db.fetchall(f"SELECT name, n FROM ({query}) ORDER BY n DESC, name LIMIT ?", (*args, limit))
    return [(row["name"], row["n"]) for row in rows]


def fan_rank(name: str, channel_id: str | None, since: str | None, exclude: tuple[str, ...] = ()) -> tuple[int, int, int] | None:
    """(posição, comandos, total de pessoas) de quem tem esse nome, ou None se a pessoa não usou o bot."""
    usage.flush()
    query, args = _fan_totals(channel_id, since, exclude)
    row = db.fetchone(f"SELECT n FROM ({query}) WHERE LOWER(name) = ?", (*args, name.lower()))
    if not row:
        return None
    above = db.fetchone(f"SELECT COUNT(*) AS c FROM ({query}) WHERE n > ?", (*args, row["n"]))["c"]
    people = db.fetchone(f"SELECT COUNT(*) AS c FROM ({query})", args)["c"]
    return above + 1, row["n"], people


usage = CommandUsage()
