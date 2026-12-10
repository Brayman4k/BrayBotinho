# -*- coding: utf-8 -*-
"""Animes pelo AniList (graphql.anilist.co), gratuito e sem chave."""
from typing import Optional

from aiohttp import ClientSession

__all__ = ("AniList", "GENRES", "STATUS", "season_of")

GENRES = {
    "Action": "ação", "Adventure": "aventura", "Comedy": "comédia", "Drama": "drama", "Ecchi": "ecchi",
    "Fantasy": "fantasia", "Horror": "terror", "Mahou Shoujo": "garota mágica", "Mecha": "mecha",
    "Music": "música", "Mystery": "mistério", "Psychological": "psicológico", "Romance": "romance",
    "Sci-Fi": "ficção científica", "Slice of Life": "cotidiano", "Sports": "esportes",
    "Supernatural": "sobrenatural", "Thriller": "suspense",
}
STATUS = {
    "FINISHED": "finalizado", "RELEASING": "em exibição", "NOT_YET_RELEASED": "ainda não estreou",
    "CANCELLED": "cancelado", "HIATUS": "em hiato",
}
FIELDS = """
    title { romaji english }
    averageScore episodes status genres format seasonYear siteUrl
    nextAiringEpisode { episode airingAt }
"""


def season_of(month: int) -> str:
    """Temporada do AniList para o mês: inverno (jan-mar), primavera, verão, outono (out-dez)."""
    return ("WINTER", "SPRING", "SUMMER", "FALL")[(month - 1) // 3]


class AniList:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    async def query(self, query: str, variables: dict) -> dict:
        async with self.session.post(
            "https://graphql.anilist.co", json={"query": query, "variables": variables}
        ) as response:
            return (await response.json())["data"]

    async def search(self, name: str) -> Optional[dict]:
        """O anime que mais combina com `name` (None se não achar)."""
        query = f"query ($search: String) {{ Page(perPage: 1) {{ media(search: $search, type: ANIME, isAdult: false, sort: SEARCH_MATCH) {{ {FIELDS} }} }} }}"
        media = (await self.query(query, {"search": name}))["Page"]["media"]
        return media[0] if media else None

    async def top(self, *, season: str = None, year: int = None, min_popularity: int = 0, limit: int = 5) -> list[dict]:
        """Os mais bem avaliados (da temporada, do ano ou de todos os tempos)."""
        query = (
            "query ($season: MediaSeason, $year: Int, $pop: Int, $limit: Int) { Page(perPage: $limit) { "
            "media(type: ANIME, isAdult: false, season: $season, seasonYear: $year, popularity_greater: $pop, "
            "format_in: [TV, TV_SHORT, ONA, OVA, MOVIE], status_in: [RELEASING, FINISHED], averageScore_greater: 0, "
            f"sort: SCORE_DESC) {{ {FIELDS} }} }} }}"
        )
        # variável null explícita faz o AniList ignorar os outros filtros: só manda as preenchidas
        variables = {k: v for k, v in {"season": season, "year": year, "pop": min_popularity, "limit": limit}.items() if v is not None}
        return (await self.query(query, variables))["Page"]["media"]
