# -*- coding: utf-8 -*-
"""Rank do Valorant pela API não oficial da HenrikDev (api.henrikdev.xyz), para o %valorant.

A Riot não libera a API oficial do Valorant para bots; a da HenrikDev é a que os bots de Twitch usam.
Precisa de uma chave básica e grátis (HENRIK_KEY no .env), com limite de 30 consultas por minuto:
cada %valorant gasta até 3 (rank, e se for preciso outra região, e a última partida), e o resultado
fica guardado por alguns minutos.
"""
from __future__ import annotations

import re
import time
from urllib.parse import quote

from aiohttp import ClientSession, ClientTimeout

__all__ = ("HenrikDev", "NotFound", "parse_riot_id", "TIERS")

API = "https://api.henrikdev.xyz/valorant"
CACHE_SECONDS = 300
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


def tier_pt(name: str) -> str:
    """"Immortal 3" -> "Imortal 3"."""
    base, _, number = (name or "Unrated").partition(" ")
    return f"{TIERS.get(base, base)} {number}".strip()


class HenrikDev:
    def __init__(self, key: str) -> None:
        self.key = key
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

    async def profile(self, name: str, tag: str) -> dict:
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
        }
        try:
            matches = await self.get(f"v1/stored-matches/{region}/{path_id}", mode="competitive", size="1")
        except LookupError:
            matches = []
        if matches:
            match = matches[0]
            stats, teams = match.get("stats") or {}, match.get("teams") or {}
            mine = (stats.get("team") or "").lower()
            other = "red" if mine == "blue" else "blue"
            won, lost = teams.get(mine), teams.get(other)
            result["match"] = {
                "result": "vitória" if (won or 0) > (lost or 0) else "derrota" if (won or 0) < (lost or 0) else "empate",
                "score": f"{won}-{lost}" if won is not None and lost is not None else "",
                "agent": (stats.get("character") or {}).get("name", ""),
                "map": ((match.get("meta") or {}).get("map") or {}).get("name", ""),
                "kda": f"{stats.get('kills', 0)}/{stats.get('deaths', 0)}/{stats.get('assists', 0)}",
            }
        self._cache[key] = (time.monotonic(), result)
        return result


def tracker_link(name: str, tag: str) -> str:
    return f"tracker.gg/valorant/profile/riot/{quote(name)}%23{quote(tag)}/overview"
