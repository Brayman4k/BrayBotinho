# -*- coding: utf-8 -*-
"""Os cartões de jogos do perfil no site: o time do %saveteam, o rank do Valorant e os números do Dead by Daylight.

As consultas usam as mesmas conexões (e as mesmas cópias guardadas) dos comandos %time, %valorant e %dbd. Como a página
é aberta para qualquer pessoa, cada serviço só atende poucas consultas novas por minuto vindas daqui: assim ninguém
gasta, abrindo perfis, o limite que os comandos do chat usam. Passou disso, aparece a última cópia, se houver.

O nome e o link do perfil da Steam não saem daqui: a página da Steam costuma ter nome verdadeiro e cidade.
"""
import asyncio
import time
from collections import deque
from datetime import timezone
from typing import Awaitable, Callable
from zoneinfo import ZoneInfo

from braybotinho import config, logger
from braybotinho.models import dbd_snapshot
from braybotinho.services import dbd
from braybotinho.services.footballdata import find_team, team_name
from braybotinho.services.henrikdev import NotFound as RiotNotFound, day_start, parse_riot_id, tracker_link, week_start

CACHE_SECONDS = 15 * 60
MAX_CACHE = 500
NEW_PER_MINUTE = 3  # consultas novas por minuto de cada serviço (o Valorant gasta até 5 pedidos em cada uma)


class Busy(Exception):
    """Passou do limite de consultas novas por minuto."""


class ProfileGames:
    def __init__(self, bot) -> None:
        self.bot = bot
        self._cache: dict[tuple[str, str], tuple[float, dict]] = {}
        self._recent: dict[str, deque] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    def component(self, command: str):
        found = self.bot.get_command(command)
        return found.component if found else None

    async def cached(self, service: str, key: str, load: Callable[[], Awaitable[dict]]) -> dict:
        """O resultado guardado, ou um novo; {"situacao": "fora"} se não der para saber agora."""
        async with self._locks.setdefault(service, asyncio.Lock()):  # dois acessos ao mesmo perfil: uma consulta só
            saved = self._cache.get((service, key))
            if saved and time.monotonic() - saved[0] < CACHE_SECONDS:
                return saved[1]
            try:
                recent = self._recent.setdefault(service, deque())
                while recent and time.monotonic() - recent[0] > 60:
                    recent.popleft()
                if len(recent) >= NEW_PER_MINUTE:
                    raise Busy(service)
                recent.append(time.monotonic())
                result = await load()
            except Exception as error:
                if not isinstance(error, Busy):
                    logger.warning(f"perfil: {service} não respondeu ({type(error).__name__})")
                return saved[1] if saved else {"situacao": "fora"}
            if len(self._cache) >= MAX_CACHE:
                self._cache.pop(next(iter(self._cache)))
            self._cache[(service, key)] = (time.monotonic(), result)
            return result

    async def load(self, team: str, riot_id: str, steam_id: str, smurf: str = "") -> dict:
        """{"time", "valorant", "dbd", "smurf"}; None no que a pessoa não salvou."""
        async def nothing() -> None:
            return None

        found = await asyncio.gather(
            self.cached("time", team.lower(), lambda: self.team(team)) if team else nothing(),
            self.cached("valorant", riot_id.lower(), lambda: self.valorant(riot_id)) if riot_id else nothing(),
            self.cached("dbd", steam_id, lambda: self.dbd(steam_id)) if steam_id else nothing(),
            self.cached("valorant", smurf.lower(), lambda: self.valorant(smurf)) if smurf else nothing(),
        )
        result = dict(zip(("time", "valorant", "dbd", "smurf"), found))
        # o nome salvo aparece mesmo quando a consulta falha
        if team:
            result["time"] = {"nome": team, **result["time"]}
        for key, account in (("valorant", riot_id), ("smurf", smurf)):
            if account:
                result[key] = {"conta": account, **result[key]}
        return result

    async def team(self, name: str) -> dict:
        cog = self.component("time")
        if not cog or not config.football_data_key:
            return {"situacao": "fora"}
        _, table = await cog.football_api.standings()
        row = find_team(table, name)
        if not row:
            return {"situacao": "nao_achei"}
        team = row["team"]
        result = {
            "situacao": "ok", "nome": team_name(team), "escudo": team.get("crest") or "", "posicao": row["position"],
            "pontos": row["points"], "vitorias": row["won"], "empates": row["draw"], "derrotas": row["lost"],
            "ultimos": "", "proximo": None,
        }
        matches, upcoming = await cog.football_api.team_matches(team["id"], limit=5)
        result["ultimos"] = "".join(cog.result_for(match, team["id"]) for match in matches)
        if upcoming:
            home = upcoming["homeTeam"]["id"] == team["id"]
            result["proximo"] = {
                "rival": team_name(upcoming["awayTeam" if home else "homeTeam"]), "em_casa": home,
                "quando": f"{cog.local_time(upcoming['utcDate']):%d/%m %H:%M}",
            }
        return result

    async def valorant(self, riot_id: str) -> dict:
        cog, parsed = self.component("valorant"), parse_riot_id(riot_id)
        if not cog or not config.henrik_key or not parsed:
            return {"situacao": "fora"}
        cog.valorant_api.key = config.henrik_key
        try:
            p = await cog.valorant_api.profile(*parsed)
        except RiotNotFound:
            return {"situacao": "nao_achei"}
        perf, week = p["performance"], p["week"]
        return {
            "situacao": "ok", "conta": f"{p['name']}#{p['tag']}", "link": "https://" + tracker_link(p["name"], p["tag"]),
            "rank": p["tier"], "rr": p["rr"], "ranking": p["leaderboard"], "maior": p["peak"],
            "kd": round(perf["kd"], 2) if perf else None, "hs": perf["hs"] if perf else None,
            "semana": {"vitorias": week["wins"], "derrotas": week["losses"], "empates": week["draws"], "rr": week["rr"]} if week else None,
        }

    async def dbd(self, steam_id: str) -> dict:
        cog = self.component("dbd")
        if not cog:
            return {"situacao": "fora"}
        cog.dbd_api.steam_key = config.steam_key
        try:
            if not (await cog.dbd_api.profile(steam_id))["public"]:
                return {"situacao": "privado"}
            raw, source = await cog.dbd_api.stats(steam_id)
        except dbd.NotFound:
            return {"situacao": "nao_achei"}
        stats = dbd.summary(raw)
        result = {"situacao": "ok", **self.dbd_numbers(stats), "hoje": None, "semana": None}
        result["horas"] = round(stats["hours"])
        if source == "steam":  # guardar a foto também faz a rotina do %dbd passar a acompanhar o perfil
            await asyncio.to_thread(dbd_snapshot.save, steam_id, raw)
            for period, start in (("hoje", day_start(config.timezone)), ("semana", week_start(config.timezone))):
                result[period] = await asyncio.to_thread(self.dbd_period, steam_id, stats, start)
        return result

    @staticmethod
    def dbd_numbers(stats: dict) -> dict:
        killer, survivor = stats["killer"], stats["survivor"]
        return {
            "horas": round(stats["hours"], 1), "fugas": survivor["escaped"], "geradores": survivor["generators"],
            "sacrificios": killer["sacrificed"], "perfeitas": killer["perfect"] + survivor["perfect"],
        }

    def dbd_period(self, steam_id: str, stats: dict, start) -> dict | None:
        """Os números desde `start`; "desde" vem preenchido se o bot começou a acompanhar no meio do período."""
        base = dbd_snapshot.baseline(steam_id, start.astimezone(timezone.utc).replace(tzinfo=None))
        if not base:
            return None
        taken_on, before, complete = base
        since = taken_on.replace(tzinfo=timezone.utc).astimezone(ZoneInfo(config.timezone))
        return {**self.dbd_numbers(dbd.difference(stats, dbd.summary(before))), "desde": "" if complete else f"{since:%d/%m %H:%M}"}

    async def steam_id(self, text: str) -> str:
        """O número da Steam a partir de um link ou nome (dbd.NotFound se não existir)."""
        cog = self.component("dbd")
        if not cog:
            raise LookupError("dbd")
        return (await cog.dbd_api.profile(text))["id"]
