# -*- coding: utf-8 -*-
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from bobotinho import config
from bobotinho.bot import Bobotinho
from bobotinho.ext.commands import Bucket, Cog, Context, cooldown, command, helper, usage
from bobotinho.services.igdb import IGDB
from bobotinho.services.tmdb import TMDB

NOT_CONFIGURED = "esse comando ainda não foi configurado neste bot (falta a chave da API)"

# período -> (nome na resposta, mínimo de avaliações para entrar no ranking)
# quem acabou de sair tem poucas avaliações, então o mínimo cresce com o período
PERIODS = {
    "semana": ("da semana", 1),
    "mes": ("do mês", 3),
    "ano": ("do ano", 20),
}
# o mesmo para filmes, em votos do TMDB (filmes recebem bem mais votos que jogos)
MOVIE_MIN_VOTES = {"semana": 10, "mes": 50, "ano": 500}
PERIOD_ALIASES = {"": "semana", "semana": "semana", "week": "semana", "mes": "mes", "mês": "mes", "month": "mes", "ano": "ano", "year": "ano"}



def top_size() -> int:
    """Como nos outros rankings: top 5 no chat; com site, top 3 e o link da lista completa."""
    return 3 if config.site_url else 5


def site_link(path: str) -> str:
    return f" | lista completa: {config.site_url.rstrip('/')}/{path}" if config.site_url else ""


class Releases(Cog):
    """Lançamentos

    Lançamentos e os mais bem avaliados de jogos e filmes
    """

    def __init__(self, bot: Bobotinho) -> None:
        self.bot = bot
        self.igdb_api = IGDB(client_id=config.client_id, secret=config.secret)
        self.tmdb_api = TMDB(key=config.tmdb_key)

    async def component_teardown(self) -> None:
        await self.igdb_api.close()
        await self.tmdb_api.close()

    @staticmethod
    def now() -> datetime:
        return datetime.now(ZoneInfo(config.timezone))

    @classmethod
    def this_week(cls) -> tuple[datetime, datetime]:
        """Segunda a domingo da semana atual, no fuso do bot."""
        today = cls.now().replace(hour=0, minute=0, second=0, microsecond=0)
        monday = today - timedelta(days=today.weekday())
        return monday, monday + timedelta(days=7)

    @classmethod
    def period(cls, name: str) -> tuple[datetime, datetime]:
        """semana: últimos 7 dias; mes: últimos 30 dias; ano: o ano atual até hoje."""
        now = cls.now()
        if name == "semana":
            return now - timedelta(days=7), now
        if name == "mes":
            return now - timedelta(days=30), now
        return now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0), now

    @staticmethod
    def day(timestamp: int) -> str:
        return datetime.fromtimestamp(timestamp, ZoneInfo(config.timezone)).strftime("%d/%m")

    @helper("veja os jogos que lançam nesta semana")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["lancamentosjogos"])
    async def jogos(self, ctx: Context) -> None:
        start, end = self.this_week()
        games = await self.igdb_api.releases(start=int(start.timestamp()), end=int(end.timestamp()), limit=top_size())
        if not games:
            return await ctx.reply("não achei nenhum lançamento de jogo nesta semana")
        entries = " | ".join(f"{game['name']} ({self.day(game['first_release_date'])})" for game in games)
        return await ctx.reply(f"lançamentos da semana: {entries} 🎮{site_link('jogos/lancamentos')}")

    @helper("veja os jogos mais bem avaliados da semana, do mês ou do ano")
    @usage("para usar: %topjogos <semana|mes|ano>")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["rankjogos"])
    async def topjogos(self, ctx: Context, period: str = "") -> None:
        period = PERIOD_ALIASES.get(period.strip().lower())
        if not period:
            return await ctx.reply(f"para usar: {ctx.prefix}topjogos <semana|mes|ano>")
        label, min_ratings = PERIODS[period]
        start, end = self.period(period)
        games = await self.igdb_api.top_rated(
            start=int(start.timestamp()), end=int(end.timestamp()), min_ratings=min_ratings, limit=top_size()
        )
        if not games:
            return await ctx.reply(f"ainda não tem jogos avaliados o suficiente {label}")
        entries = " | ".join(
            f"{i}º {game['name']} ({round(game['total_rating'])})" for i, game in enumerate(games, start=1)
        )
        return await ctx.reply(f"jogos mais bem avaliados {label}: {entries} 🏆{site_link(f'jogos/top?periodo={period}')}")


    @staticmethod
    def movie_day(release_date: str) -> str:
        return f"{release_date[8:10]}/{release_date[5:7]}" if release_date else "?"

    @helper("veja os filmes que estreiam nos cinemas do Brasil nesta semana")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["estreias", "lancamentosfilmes"])
    async def filmes(self, ctx: Context) -> None:
        if not config.tmdb_key:
            return await ctx.reply(NOT_CONFIGURED)
        start, end = self.this_week()
        movies = await self.tmdb_api.releases(start=start.date(), end=(end - timedelta(days=1)).date(), limit=top_size())
        if not movies:
            return await ctx.reply("não achei nenhuma estreia nos cinemas nesta semana")
        entries = " | ".join(f"{movie['title']} ({self.movie_day(movie.get('release_date'))})" for movie in movies)
        return await ctx.reply(f"estreias da semana nos cinemas: {entries} 🎬{site_link('filmes/estreias')}")

    @helper("veja os filmes mais bem avaliados da semana, do mês ou do ano")
    @usage("para usar: %topfilmes <semana|mes|ano>")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["rankfilmes"])
    async def topfilmes(self, ctx: Context, period: str = "") -> None:
        if not config.tmdb_key:
            return await ctx.reply(NOT_CONFIGURED)
        period = PERIOD_ALIASES.get(period.strip().lower())
        if not period:
            return await ctx.reply(f"para usar: {ctx.prefix}topfilmes <semana|mes|ano>")
        label = PERIODS[period][0]
        start, end = self.period(period)
        movies = await self.tmdb_api.top_rated(
            start=start.date(), end=end.date(), min_votes=MOVIE_MIN_VOTES[period], limit=top_size()
        )
        if not movies:
            return await ctx.reply(f"ainda não tem filmes avaliados o suficiente {label}")
        entries = " | ".join(
            f"{i}º {movie['title']} ({movie['vote_average']:.1f})" for i, movie in enumerate(movies, start=1)
        )
        return await ctx.reply(f"filmes mais bem avaliados {label}: {entries} 🏆{site_link(f'filmes/top?periodo={period}')}")


async def setup(bot: Bobotinho) -> None:
    await bot.add_component(Releases(bot))
