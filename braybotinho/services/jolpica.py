# -*- coding: utf-8 -*-
"""Fórmula 1 pela Jolpica (api.jolpi.ca, sucessora da Ergast), gratuita e sem chave."""
from datetime import datetime, timezone
from typing import Optional

from aiohttp import ClientSession

__all__ = ("Jolpica", "race_name", "session_start")


def race_name(race: dict) -> str:
    """"Abu Dhabi Grand Prix" -> "GP Abu Dhabi"."""
    name = race["raceName"]
    return f"GP {name.removesuffix(' Grand Prix')}" if name.endswith(" Grand Prix") else name


def session_start(session: dict) -> Optional[datetime]:
    """Data e hora (UTC) de uma corrida ou sessão ({"date": ..., "time": ...})."""
    if not session or not session.get("date"):
        return None
    time = (session.get("time") or "00:00:00Z").rstrip("Z")
    return datetime.fromisoformat(f"{session['date']}T{time}").replace(tzinfo=timezone.utc)


class Jolpica:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    async def get(self, path: str, limit: int = 30) -> dict:
        async with self.session.get(f"https://api.jolpi.ca/ergast/f1/{path}.json", params={"limit": limit}) as response:
            return (await response.json())["MRData"]

    async def next_race(self) -> Optional[dict]:
        races = (await self.get("current/next"))["RaceTable"]["Races"]
        return races[0] if races else None

    async def last_results(self, limit: int = 3) -> Optional[dict]:
        races = (await self.get("current/last/results", limit=limit))["RaceTable"]["Races"]
        return races[0] if races else None

    async def driver_standings(self, limit: int = 5) -> tuple[str, list[dict]]:
        table = (await self.get("current/driverStandings", limit=limit))["StandingsTable"]
        lists = table["StandingsLists"]
        return table["season"], (lists[0]["DriverStandings"] if lists else [])

    async def constructor_standings(self, limit: int = 5) -> tuple[str, list[dict]]:
        table = (await self.get("current/constructorStandings", limit=limit))["StandingsTable"]
        lists = table["StandingsLists"]
        return table["season"], (lists[0]["ConstructorStandings"] if lists else [])
