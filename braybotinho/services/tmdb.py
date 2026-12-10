# -*- coding: utf-8 -*-
"""Filmes pelo TMDB (themoviedb.org), gratuito para uso não comercial, com chave (TMDB_KEY)."""
from datetime import date, timedelta

from aiohttp import ClientSession

__all__ = ("TMDB",)

# relançamentos de clássicos também têm "estreia" no Brasil: só entram filmes lançados
# no mundo há menos de um ano (os filmes costumam chegar aqui meses depois)
RERELEASE_CUTOFF = timedelta(days=365)


class TMDB:
    def __init__(self, *, key: str, session: ClientSession = None) -> None:
        self.key = key
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    async def discover(self, **params) -> list[dict]:
        async with self.session.get(
            "https://api.themoviedb.org/3/discover/movie",
            params={"api_key": self.key, "language": "pt-BR", "include_adult": "false", **params},
        ) as response:
            return (await response.json()).get("results") or []

    async def title(self, tmdb_id: int, *, tv: bool = False) -> str:
        """Título em português de um filme (ou série) pelo id do TMDB ("" se não achar)."""
        try:
            async with self.session.get(
                f"https://api.themoviedb.org/3/{'tv' if tv else 'movie'}/{tmdb_id}",
                params={"api_key": self.key, "language": "pt-BR"},
            ) as response:
                data = await response.json()
        except Exception:
            return ""
        return data.get("name" if tv else "title") or ""

    async def releases(self, *, start: date, end: date, region: str = "BR", limit: int = 5) -> list[dict]:
        """Estreias nos cinemas de `region` entre `start` e `end` (inclusive), as mais populares primeiro."""
        movies = await self.discover(
            region=region,
            with_release_type="2|3",  # cinema (limitado ou amplo)
            sort_by="popularity.desc",
            **{
                "release_date.gte": start.isoformat(),
                "release_date.lte": end.isoformat(),
                "primary_release_date.gte": (start - RERELEASE_CUTOFF).isoformat(),
            },
        )
        return movies[:limit]

    async def top_rated(self, *, start: date, end: date, min_votes: int, limit: int = 5) -> list[dict]:
        """Filmes lançados entre `start` e `end` com pelo menos `min_votes` votos, pela nota (0 a 10)."""
        movies = await self.discover(
            sort_by="vote_average.desc",
            **{
                "primary_release_date.gte": start.isoformat(),
                "primary_release_date.lte": end.isoformat(),
                "vote_count.gte": min_votes,
            },
        )
        return movies[:limit]
