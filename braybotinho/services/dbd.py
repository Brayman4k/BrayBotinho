# -*- coding: utf-8 -*-
"""Estatísticas do Dead by Daylight de um perfil da Steam, para o %dbd.

- Steam ID: o perfil pode vir como link (steamcommunity.com/id/nome ou /profiles/7656...), como o nome do
  link ou como o número; a página pública do perfil (?xml=1) diz o número e o nome, sem chave.
- Steam Web API (chave grátis, STEAM_KEY no .env): os números atualizados depois de cada partida; é a fonte
  principal e a das fotos do %dbd hoje e semana.
- dbd.tricky.lol (grátis, sem chave): a reserva, quando não há chave ou a Steam falha; é uma cópia guardada pelo
  site, que pode estar atrasada.
- Só funciona com perfis públicos na Steam (quem joga no Epic ou no console fica de fora).
"""
import re
import time
from functools import lru_cache
from pathlib import Path
from html import unescape

from aiohttp import ClientSession, ClientTimeout

__all__ = ("DeadByDaylight", "NotFound", "PrivateProfile", "parse_profile")

TRICKY = "https://dbd.tricky.lol/api"
CATALOG_SECONDS = 24 * 3600  # perks e personagens
PERKS_PT = Path(__file__).resolve().parent.parent / "data" / "perks_pt.txt"


@lru_cache(maxsize=1)
def perks_pt() -> dict[str, str]:
    """id da perk no dbd.tricky.lol -> nome em português (da wiki oficial; as que faltam ficam em inglês)."""
    names = {}
    for line in PERKS_PT.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            perk_id, _, name = line.split("|", 2)
            names[perk_id] = name
    return names
STEAM_API = "https://api.steampowered.com"
APP_ID = "381210"

# nome da estatística na Steam -> nome no dbd.tricky.lol (o formato que o resto do bot usa)
STEAM_STATS = {
    "DBD_BloodwebPoints": "general.bloodpoints",
    "DBD_SacrificedCampers": "killer.survivors_sacrificed",
    "DBD_KilledCampers": "killer.survivors_killed",
    "DBD_SlasherMaxScoreByCategory": "killer.perfect_games",
    "DBD_Escape": "survivor.escaped",
    "DBD_EscapeThroughHatch": "survivor.escaped_through_hatch",
    "DBD_GeneratorPct_float": "survivor.generators_repaired",
    "DBD_HealPct_float": "survivor.survivors_healed",
    "DBD_CamperMaxScoreByCategory": "survivor.perfect_games",
}
COMMUNITY = "https://steamcommunity.com"
CACHE_SECONDS = 300

STEAM_ID = re.compile(r"\b(7656119\d{10})\b")
PROFILE_LINK = re.compile(r"steamcommunity\.com/(?P<kind>id|profiles)/(?P<value>[^/?#\s]+)", re.I)
VANITY = re.compile(r"^[A-Za-z0-9_-]{2,32}$")


class NotFound(LookupError):
    """O perfil não existe, ou nunca jogou Dead by Daylight."""


class PrivateProfile(LookupError):
    """O perfil existe, mas é privado: a Steam não mostra as estatísticas."""


def parse_profile(text: str) -> tuple[str, str] | None:
    """("id", "7656...") para um número ou link /profiles/, ("vanity", "nome") para um link /id/ ou o nome."""
    text = (text or "").strip()
    if link := PROFILE_LINK.search(text):
        kind, value = link["kind"].lower(), link["value"]
        if kind == "profiles":
            return ("id", value) if STEAM_ID.fullmatch(value) else None
        return ("vanity", value)
    if STEAM_ID.fullmatch(text):
        return ("id", text)
    if VANITY.match(text):
        return ("vanity", text)
    return None


class DeadByDaylight:
    def __init__(self, steam_key: str = "") -> None:
        self.steam_key = steam_key
        self.session: ClientSession | None = None
        self._profiles: dict[str, dict] = {}
        self._cache: dict[str, tuple[float, dict]] = {}

    async def close(self) -> None:
        if self.session:
            await self.session.close()

    def _session(self) -> ClientSession:
        if self.session is None:
            self.session = ClientSession(timeout=ClientTimeout(total=20), headers={"User-Agent": "Mozilla/5.0 BrayBotinho"})
        return self.session

    async def profile(self, text: str) -> dict:
        """{"id": "7656...", "name": "Brayman4K", "public": True} a partir de um link, nome ou número."""
        parsed = parse_profile(text)
        if not parsed:
            raise NotFound(text)
        kind, value = parsed
        key = f"{kind}:{value.lower()}"
        if key in self._profiles:
            return self._profiles[key]
        path = f"profiles/{value}" if kind == "id" else f"id/{value}"
        async with self._session().get(f"{COMMUNITY}/{path}/", params={"xml": "1"}) as response:
            body = await response.text()
            if response.status != 200:
                raise LookupError(f"Steam respondeu {response.status}")
        steam_id = re.search(r"<steamID64>(\d+)</steamID64>", body)
        if not steam_id:
            raise NotFound(text)
        name = re.search(r"<steamID><!\[CDATA\[(.*?)\]\]></steamID>", body, re.S)
        privacy = re.search(r"<privacyState>(\w+)</privacyState>", body)
        found = {
            "id": steam_id[1],
            "name": unescape(name[1]).strip() if name else value,
            "public": (privacy[1] if privacy else "public") == "public",
        }
        self._profiles[key] = found
        return found

    async def steam_stats(self, steam_id: str) -> dict:
        """Os números da Steam, já com os nomes do dbd.tricky.lol, mais o tempo de jogo (playtime, em minutos)."""
        params = {"appid": APP_ID, "steamid": steam_id, "key": self.steam_key}
        async with self._session().get(f"{STEAM_API}/ISteamUserStats/GetUserStatsForGame/v2/", params=params) as response:
            if response.status in (400, 403, 500):  # perfil privado ou que nunca jogou: a Steam não diz qual
                raise NotFound(steam_id)
            if response.status != 200:
                raise LookupError(f"Steam respondeu {response.status}")
            data = await response.json(content_type=None)
        found = {item["name"]: item["value"] for item in (data.get("playerstats") or {}).get("stats") or []}
        if not found:
            raise NotFound(steam_id)
        stats = {mine: round(found.get(theirs) or 0) for theirs, mine in STEAM_STATS.items()}
        params = {"steamid": steam_id, "key": self.steam_key, "appids_filter[0]": APP_ID, "include_played_free_games": "1"}
        try:
            async with self._session().get(f"{STEAM_API}/IPlayerService/GetOwnedGames/v1/", params=params) as response:
                games = (await response.json(content_type=None)).get("response", {}).get("games") or [] if response.status == 200 else []
        except Exception:
            games = []
        stats["playtime"] = next((g.get("playtime_forever") or 0 for g in games if str(g.get("appid")) == APP_ID), 0)
        return stats

    async def stats(self, steam_id: str) -> tuple[dict, str]:
        """(números, fonte): da Steam, se houver chave; senão, ou se a Steam falhar, do dbd.tricky.lol."""
        if self.steam_key:
            try:
                return await self.steam_stats(steam_id), "steam"
            except Exception:
                pass
        return await self.tricky_stats(steam_id), "tricky"

    async def tricky_stats(self, steam_id: str) -> dict:
        """As estatísticas guardadas pelo dbd.tricky.lol (chaves como "survivor.escaped")."""
        cached = self._cache.get(steam_id)
        if cached and time.monotonic() - cached[0] < CACHE_SECONDS:
            return cached[1]
        async with self._session().get(f"{TRICKY}/playerstats", params={"steamid": steam_id}) as response:
            if response.status == 404:
                raise NotFound(steam_id)
            if response.status != 200:
                raise LookupError(f"dbd.tricky.lol respondeu {response.status}")
            data = await response.json(content_type=None)
        if not isinstance(data, dict) or not data:
            raise NotFound(steam_id)
        self._cache[steam_id] = (time.monotonic(), data)
        return data


    async def _tricky(self, path: str) -> dict:
        async with self._session().get(f"{TRICKY}/{path}") as response:
            if response.status != 200:
                raise LookupError(f"dbd.tricky.lol respondeu {response.status}")
            data = await response.json(content_type=None)
        if not isinstance(data, dict) or not data:
            raise LookupError(f"dbd.tricky.lol mandou {path} vazio")
        return data

    async def _catalog(self, path: str) -> dict:
        """Lista de perks ou de personagens, guardada por um dia (mudam só com capítulo novo)."""
        cached = self._cache.get(f"/{path}")
        if cached and time.monotonic() - cached[0] < CATALOG_SECONDS:
            return cached[1]
        data = await self._tricky(path)
        self._cache[f"/{path}"] = (time.monotonic(), data)
        return data

    async def shrine(self) -> dict:
        """O santuário de segredos da semana: {"end": timestamp, "perks": [{name, character, role, shards}]}."""
        cached = self._cache.get("/shrine")
        if cached and time.time() < cached[1]["end"]:
            return cached[1]
        data = await self._tricky("shrine")
        perks, characters = await self._catalog("perks"), await self._catalog("characters")
        found = []
        for item in data.get("perks") or []:
            perk = perks.get(item.get("id")) or {}
            character = characters.get(str(perk.get("character"))) or {}
            found.append({
                "name": perks_pt().get(item.get("id")) or perk.get("name") or item.get("id"),
                "character": character.get("name") or "",
                "role": perk.get("role") or "",
                "shards": item.get("shards") or 0,
            })
        result = {"end": int(data.get("end") or 0), "perks": found}
        if found:
            self._cache["/shrine"] = (time.monotonic(), result)
        return result


def number(value: float) -> str:
    """1234567 -> "1.234.567"."""
    return f"{int(value):,}".replace(",", ".")


def millions(value: float) -> str:
    """440414262 -> "440 mi", 1500000 -> "1,5 mi", 98000 -> "98.000"."""
    if value >= 1_000_000:
        text = f"{value / 1_000_000:.1f}".rstrip("0").rstrip(".") if value < 10_000_000 else f"{value / 1_000_000:.0f}"
        return f"{text.replace('.', ',')} mi"
    return number(value)


def summary(stats: dict) -> dict:
    """Os números que o %dbd mostra, a partir das chaves do dbd.tricky.lol ("survivor.escaped" etc.)."""
    get = lambda key: stats.get(key) or 0
    return {
        "hours": get("playtime") / 60,  # o dbd.tricky.lol dá o tempo de jogo em minutos
        "bloodpoints": get("general.bloodpoints"),
        "killer": {
            "sacrificed": get("killer.survivors_sacrificed"),
            "killed": get("killer.survivors_killed"),
            "perfect": get("killer.perfect_games"),
        },
        "survivor": {
            "escaped": get("survivor.escaped"),
            "hatch": get("survivor.escaped_through_hatch"),
            "generators": get("survivor.generators_repaired"),
            "healed": get("survivor.survivors_healed"),
            "perfect": get("survivor.perfect_games"),
        },
        "updated": stats.get("updated_at") or 0,
    }


def difference(now: dict, before: dict) -> dict:
    """O que mudou entre duas fotos (as duas no formato de summary)."""
    def sub(a, b):
        return {k: sub(v, b.get(k) or {}) if isinstance(v, dict) else max(0, (v or 0) - (b.get(k) or 0)) for k, v in a.items()}
    return sub(now, before)
