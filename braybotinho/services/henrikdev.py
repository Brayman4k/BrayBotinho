# -*- coding: utf-8 -*-
"""Rank do Valorant pela API não oficial da HenrikDev (api.henrikdev.xyz), para o %valorant.

A Riot não libera a API oficial do Valorant para bots; a da HenrikDev é a que os bots de Twitch usam.
Precisa de uma chave básica e grátis (HENRIK_KEY no .env), com limite de 30 consultas por minuto:
cada jogador gasta de 2 a 5 (rank, últimas competitivas e, se jogou na semana, o histórico de RR
ao vivo e às vezes o guardado; mais 1 se precisar procurar outra região), e o resultado fica guardado por alguns minutos: trocar de %valorant para %valorant semana ou kda
no mesmo jogador não gasta consulta nova.
"""
from __future__ import annotations

import re
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from urllib.parse import quote, unquote
from zoneinfo import ZoneInfo

from aiohttp import ClientSession, ClientTimeout

__all__ = ("HenrikDev", "NotFound", "parse_riot_id", "TIERS")

API = "https://api.henrikdev.xyz/valorant"
CACHE_SECONDS = 300
RECENT = 50  # competitivas olhadas para o placar do dia e da semana (cobre a semana até de quem joga muito)
PERFORMANCE = 20  # competitivas usadas no K/D, KDA e HS%
RIOT_ID = re.compile(r"^\s*@?(?P<name>[^#]{3,16})\s*#\s*(?P<tag>[^#\s]{3,5})\s*$")

TIERS = {
    "Unrated": "sem rank", "Iron": "Ferro", "Bronze": "Bronze", "Silver": "Prata", "Gold": "Ouro",
    "Platinum": "Platina", "Diamond": "Diamante", "Ascendant": "Ascendente", "Immortal": "Imortal", "Radiant": "Radiante",
}


class NotFound(LookupError):
    pass


TRACKER_LINK = re.compile(r"/profile/riot/(?P<id>[^/?#\s]+)", re.I)


def visible(text: str) -> str:
    """Tira os caracteres invisíveis, como o que o Chatterino e o 7TV põem no fim de uma mensagem repetida."""
    return "".join(ch for ch in text if unicodedata.category(ch) not in ("Cf", "Cn", "Co", "Cc") or ch in "\t\n")


def parse_riot_id(text: str) -> tuple[str, str] | None:
    """("tisora", "zzz") a partir de "tisora#zzz" (o nome pode ter espaços e qualquer letra, como 愛)
    ou de um link do perfil no tracker.gg (tracker.gg/valorant/profile/riot/tisora%23zzz/overview)."""
    text = visible(text or "")
    if link := TRACKER_LINK.search(text):
        text = unquote(link["id"])
    match = RIOT_ID.match(text)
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


def week_start(tz: str, now: datetime | None = None) -> datetime:
    """Segunda-feira, meia-noite, no fuso `tz`."""
    start = day_start(tz, now)
    return start - timedelta(days=start.weekday())


def match_result(match: dict) -> str:
    stats, teams = match.get("stats") or {}, match.get("teams") or {}
    mine = (stats.get("team") or "").lower()
    won, lost = teams.get(mine) or 0, teams.get("red" if mine == "blue" else "blue") or 0
    return "vitória" if won > lost else "derrota" if won < lost else "empate"


def played_since(matches: list[dict], start: datetime) -> list[dict]:
    return [m for m in matches if (date := parse_date((m.get("meta") or {}).get("started_at"))) and date >= start]


def match_id(match: dict) -> str:
    return (match.get("meta") or {}).get("id") or ""


def period(matches: list[dict], rr_by_match: dict[str, int], start: datetime) -> dict | None:
    """Vitórias, derrotas, empates e o RR somado das competitivas desde `start` (None se não jogou).

    O RR é a soma do ganho ou perda de cada partida, achada pelo id dela no histórico de RR; se faltar
    alguma, o RR fica de fora (None) em vez de sair uma soma errada."""
    played = played_since(matches, start)
    if not played:
        return None
    results = [match_result(m) for m in played]
    ids = [match_id(m) for m in played]
    rr = sum(rr_by_match[i] for i in ids) if all(i in rr_by_match for i in ids) else None
    return {"wins": results.count("vitória"), "losses": results.count("derrota"), "draws": results.count("empate"), "rr": rr}


def performance(matches: list[dict]) -> dict | None:
    """K/D, KDA, médias por partida, HS% e vitórias nas competitivas dadas."""
    if not matches:
        return None
    total = {"kills": 0, "deaths": 0, "assists": 0, "head": 0, "shots": 0}
    for match in matches:
        stats = match.get("stats") or {}
        shots = stats.get("shots") or {}
        for field in ("kills", "deaths", "assists"):
            total[field] += stats.get(field) or 0
        total["head"] += shots.get("head") or 0
        total["shots"] += (shots.get("head") or 0) + (shots.get("body") or 0) + (shots.get("leg") or 0)
    games = len(matches)
    deaths = total["deaths"] or 1
    return {
        "games": games,
        "wins": [match_result(m) for m in matches].count("vitória"),
        "kd": total["kills"] / deaths,
        "kda": (total["kills"] + total["assists"]) / deaths,
        "average": f"{round(total['kills'] / games)}/{round(total['deaths'] / games)}/{round(total['assists'] / games)}",
        "hs": round(100 * total["head"] / total["shots"]) if total["shots"] else None,
    }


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
        result = data.get("data")
        return {} if result is None else result  # lista vazia continua lista

    async def rr_by_match(self, region: str, path_id: str, needed: list[dict]) -> dict[str, int]:
        """{id da partida: RR ganho ou perdido} para as competitivas em `needed`.

        Primeiro o histórico ao vivo (as 10 últimas competitivas, para qualquer conta); se faltar alguma,
        o histórico guardado pela HenrikDev (mais longo, mas só existe para algumas contas)."""
        found: dict[str, int] = {}
        if not needed:
            return found
        for path, params in ((f"v2/mmr-history/{region}/pc/{path_id}", {}),
                             (f"v2/stored-mmr-history/{region}/pc/{path_id}", {"size": str(RECENT)})):
            try:
                history = await self.get(path, **params)
            except Exception:  # sem o histórico, o placar sai sem o RR
                continue
            history = history if isinstance(history, list) else (history or {}).get("history", [])
            for entry in history:
                if entry.get("match_id") and entry.get("last_change") is not None:
                    found.setdefault(entry["match_id"], entry["last_change"])
            if all(match_id(m) in found for m in needed):
                break
        return found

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
            "week": None,
            "performance": None,
        }
        try:
            matches = await self.get(f"v1/stored-matches/{region}/{path_id}", mode="competitive", size=str(RECENT))
        except LookupError:
            matches = []
        rr_by_match = await self.rr_by_match(region, path_id, played_since(matches, week_start(self.tz, now)))
        result["today"] = period(matches, rr_by_match, day_start(self.tz, now))
        result["week"] = period(matches, rr_by_match, week_start(self.tz, now))
        result["performance"] = performance(matches[:PERFORMANCE])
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
