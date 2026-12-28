# -*- coding: utf-8 -*-
"""Brasileirão pelo football-data.org, gratuito com chave (FOOTBALL_DATA_KEY). O plano grátis aceita 10 pedidos por minuto,
então as respostas ficam guardadas por alguns minutos."""
import re
import time
import unicodedata
from typing import Optional

from aiohttp import ClientResponseError, ClientSession

__all__ = ("FootballData", "team_name", "find_team")

# nomes como o torcedor fala (a API usa alguns nomes estranhos, como "Paranaense" e "Mineiro")
NAMES = {
    "CA Paranaense": "Athletico-PR", "CA Mineiro": "Atlético-MG", "Atlético Goianiense": "Atlético-GO",
    "SC Corinthians Paulista": "Corinthians", "Clube do Remo": "Remo", "RB Bragantino": "Bragantino",
}
# apelidos -> nome curto da API (sem acento, minúsculo)
NICKNAMES = {
    "mengao": "flamengo", "mengo": "flamengo", "fla": "flamengo", "urubu": "flamengo",
    "verdao": "palmeiras", "porco": "palmeiras", "palestra": "palmeiras",
    "timao": "corinthians", "coringao": "corinthians", "curintia": "corinthians",
    "tricolor": "sao paulo", "spfc": "sao paulo", "saopaulo": "sao paulo",
    "galo": "mineiro", "atletico mg": "mineiro", "atleticomg": "mineiro", "atletico mineiro": "mineiro",
    "furacao": "paranaense", "athletico": "paranaense", "athletico pr": "paranaense", "cap": "paranaense",
    "fogao": "botafogo", "glorioso": "botafogo", "vasco": "vasco da gama", "vascao": "vasco da gama", "gigante": "vasco da gama",
    "flu": "fluminense", "fluzao": "fluminense", "raposa": "cruzeiro", "cabuloso": "cruzeiro",
    "peixe": "santos", "inter": "internacional", "colorado": "internacional", "tricolor gaucho": "gremio", "imortal": "gremio",
    "massa bruta": "bragantino", "red bull": "bragantino", "leao": "vitoria", "chape": "chapecoense", "coxa": "coritiba",
    "leao azul": "clube do remo", "remo": "clube do remo", "esquadrao": "bahia", "tricolor de aco": "bahia",
}


def simplify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^a-z0-9]", " ", text).split())


def team_name(team: dict) -> str:
    return NAMES.get(team["name"], team.get("shortName") or team["name"])


def find_team(table: list[dict], query: str) -> Optional[dict]:
    """Linha da tabela do time pelo nome, apelido ou sigla."""
    query = simplify(query)
    query = NICKNAMES.get(query, NICKNAMES.get(query.replace(" ", ""), query))
    for match in (
        lambda row: query in (simplify(row["team"]["shortName"]), simplify(team_name(row["team"])), simplify(row["team"]["tla"])),
        lambda row: simplify(row["team"]["name"]) == query,
        lambda row: query in simplify(row["team"]["name"]) or query in simplify(team_name(row["team"])),
    ):
        found = [row for row in table if match(row)]
        if found:
            return found[0]
    return None


class FootballData:
    CACHE_SECONDS = 900

    def __init__(self, *, key: str, session: ClientSession = None) -> None:
        self.key = key
        self.session = session or ClientSession(raise_for_status=True, headers={"X-Auth-Token": key})
        self.cache: dict[str, tuple[float, dict]] = {}

    async def close(self) -> None:
        await self.session.close()

    async def get(self, path: str, **params) -> dict:
        cache_key = path + str(sorted(params.items()))
        cached = self.cache.get(cache_key)
        if cached and time.monotonic() - cached[0] < self.CACHE_SECONDS:
            return cached[1]
        async with self.session.get(f"https://api.football-data.org/v4/{path}", params=params) as response:
            data = await response.json()
        self.cache[cache_key] = (time.monotonic(), data)
        return data

    async def standings(self, competition: str = "BSA") -> tuple[dict, list[dict]]:
        """(temporada, tabela) do campeonato."""
        data = await self.get(f"competitions/{competition}/standings")
        table = next((s["table"] for s in data.get("standings", []) if s.get("type") == "TOTAL"), [])
        return data.get("season") or {}, table

    async def matches(self, competition: str) -> list[dict]:
        """Todos os jogos da temporada atual do campeonato, em ordem de data."""
        data = await self.get(f"competitions/{competition}/matches")
        return sorted(data.get("matches") or [], key=lambda match: match["utcDate"])

    async def team_matches(self, team_id: int, limit: int = 5) -> tuple[list[dict], Optional[dict]]:
        """(últimos `limit` jogos, próximo jogo) do time. ([], None) se estourar o limite da API.

        O plano grátis às vezes recusa (403) os jogos por time; aí valem os do Brasileirão, que ele sempre mostra."""
        try:
            try:
                data = await self.get(f"teams/{team_id}/matches")
                matches = sorted(data.get("matches") or [], key=lambda match: match["utcDate"])
            except ClientResponseError as error:
                if error.status != 403:
                    raise
                matches = [m for m in await self.matches("BSA") if team_id in (m["homeTeam"].get("id"), m["awayTeam"].get("id"))]
        except ClientResponseError as error:
            if error.status in (403, 429):  # sem os jogos, a posição na tabela ainda aparece
                return [], None
            raise
        finished = [match for match in matches if match["status"] == "FINISHED"]
        upcoming = [match for match in matches if match["status"] in ("SCHEDULED", "TIMED")]
        return finished[-limit:], (upcoming[0] if upcoming else None)
