# -*- coding: utf-8 -*-
"""Rank do Valorant pela API não oficial da HenrikDev (api.henrikdev.xyz), para o %valorant.

A Riot não libera a API oficial do Valorant para bots; a da HenrikDev é a que os bots de Twitch usam.
Precisa de uma chave básica e grátis (HENRIK_KEY no .env), com limite de 30 consultas por minuto:
cada %valorant gasta 3 (rank, últimas competitivas e histórico de RR; 4 se precisar procurar outra
região), e o resultado fica guardado por alguns minutos.
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from urllib.parse import quote
from zoneinfo import ZoneInfo

from aiohttp import ClientSession, ClientTimeout

__all__ = ("HenrikDev", "NotFound", "parse_riot_id", "TIERS")

API = "https://api.henrikdev.xyz/valorant"
CACHE_SECONDS = 300
RECENT = 20  # competitivas olhadas para o placar do dia
RIOT_ID = re.compile(r"^\s*@?(?P<name>[^#]{3,16})\s*#\s*(?P<tag>[^#\s]{3,5})\s*$")

TIERS = {
    "Unrated": "sem rank", "Iron": "Ferro", "Bronze": "Bronze", "Silver": "Prata", "Gold": "Ouro",
    "Platinum": "Platina", "Diamond": "Diamante", "Ascendant": "Ascendente", "Immortal": "Imortal", "Radiant": "Radiante",
}


class NotFound(LookupError):
    pass


def parse_riot_id(text: str) -> tuple[str, str] | None:
    """("tisora", "zzz") a partir de "tisora#zzz" (o nome pode ter espaços)."""
    match = RIOT_ID.match(text or "")
    return (match["name"].strip(), match["tag"].strip()) if match else None


def parse_date(text: str) -> datetime | None:
    try:
        return datetime.fromisoformat((text or "").replace("Z", "+00:00"))
    except ValueError:
        return None


def day_start(tz: str, now: datetime | None = None) -> datetime:
    """Meia-noite de hoje no fuso `tz`, para comparar com as datas da API (em UTC)."""
    now = (now or datetime.now(timezone.utc)).astimezone(ZoneInfo(tz))
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


def match_result(match: dict) -> str:
    stats, teams = match.get("stats") or {}, match.get("teams") or {}
    mine = (stats.get("team") or "").lower()
    won, lost = teams.get(mine) or 0, teams.get("red" if mine == "blue" else "blue") or 0
    return "vitória" if won > lost else "derrota" if won < lost else "empate"


def tier_pt(name: str) -> str:
    """"Immortal 3" -> "Imortal 3"."""
    base, _, number = (name or "Unrated").partition(" ")
    return f"{TIERS.get(base, base)} {number}".strip()


class HenrikDev:
    def __init__(self, key: str, tz: str = "America/Sao_Paulo") -> None:
        self.key = key
        self.tz = tz
        self.session: ClientSession | None = None
        self._cache: dict[str, tuple[float, dict]] = {}

    async def close(self) -> None:
        if self.session:
            await self.session.close()

    async def get(self, path: str, **params) -> dict:
        if self.session is None:
            self.session = ClientSession(timeout=ClientTimeout(total=15))
        async with self.session.get(f"{API}/{path}", params=params or None, headers={"Authorization": self.key}) as response:
            data = await response.json(content_type=None)
            if response.status == 404:
                raise NotFound(path)
            if response.status != 200:
                raise LookupError(f"HenrikDev respondeu {response.status}")
        return data.get("data") or {}

    async def profile(self, name: str, tag: str, *, now: datetime | None = None) -> dict:
        """Rank atual, RR, último ganho/perda, maior rank, posição no ranking e a última competitiva.

        Procura primeiro no servidor do Brasil; se a conta não tiver rank lá, usa a região da conta.
        """
        key = f"{name}#{tag}".lower()
        cached = self._cache.get(key)
        if cached and time.monotonic() - cached[0] < CACHE_SECONDS:
            return cached[1]
        path_id = f"{quote(name)}/{quote(tag)}"
        region = "br"
        try:
            mmr = await self.get(f"v3/mmr/br/pc/{path_id}")
        except NotFound:
            account = await self.get(f"v2/account/{path_id}")  # NotFound aqui: a conta não existe
            region = account.get("region") or "na"
            mmr = await self.get(f"v3/mmr/{region}/pc/{path_id}")
        current = mmr.get("current") or {}
        peak = mmr.get("peak") or {}
        account = mmr.get("account") or {}
        result = {
            "name": account.get("name") or name,
            "tag": account.get("tag") or tag,
            "tier": tier_pt((current.get("tier") or {}).get("name", "")),
            "rr": current.get("rr") or 0,
            "last_change": current.get("last_change"),
            "leaderboard": (current.get("leaderboard_placement") or {}).get("rank"),
            "peak": tier_pt((peak.get("tier") or {}).get("name", "")) if peak else "",
            "match": None,
            "today": None,
        }
        try:
            matches = await self.get(f"v1/stored-matches/{region}/{path_id}", mode="competitive", size=str(RECENT))
        except LookupError:
            matches = []
        start = day_start(self.tz, now)
        today = [m for m in matches if (date := parse_date((m.get("meta") or {}).get("started_at"))) and date >= start]
        if today:
            results = [match_result(m) for m in today]
            rr = None
            try:
                history = await self.get(f"v2/stored-mmr-history/{region}/pc/{path_id}", size=str(RECENT))
                history = history if isinstance(history, list) else history.get("history", [])
                rr = sum(h.get("last_change") or 0 for h in history if (date := parse_date(h.get("date"))) and date >= start)
            except LookupError:
                pass
            result["today"] = {"wins": results.count("vitória"), "losses": results.count("derrota"),
                               "draws": results.count("empate"), "rr": rr}
        if matches:
            match = matches[0]
            stats, teams = match.get("stats") or {}, match.get("teams") or {}
            mine = (stats.get("team") or "").lower()
            other = "red" if mine == "blue" else "blue"
            won, lost = teams.get(mine), teams.get(other)
            result["match"] = {
                "result": match_result(match),
                "score": f"{won}-{lost}" if won is not None and lost is not None else "",
                "agent": (stats.get("character") or {}).get("name", ""),
                "map": ((match.get("meta") or {}).get("map") or {}).get("name", ""),
                "kda": f"{stats.get('kills', 0)}/{stats.get('deaths', 0)}/{stats.get('assists', 0)}",
            }
        self._cache[key] = (time.monotonic(), result)
        return result


def tracker_link(name: str, tag: str) -> str:
    return f"tracker.gg/valorant/profile/riot/{quote(name)}%23{quote(tag)}/overview"
