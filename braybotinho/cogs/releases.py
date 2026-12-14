# -*- coding: utf-8 -*-
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from braybotinho import config
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Bucket, Cog, Context, cooldown, command, examples, helper, usage
import time

from braybotinho.services.anilist import GENRES, STATUS, AniList, season_of
from braybotinho.services.fortnite import Fortnite, vbucks
from braybotinho.services.gamerpower import PLATFORMS, GamerPower
from braybotinho.services.igdb import IGDB
from braybotinho.services.mcu import MCU
from braybotinho.services.promo import Promo
from braybotinho.services.tmdb import TMDB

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
NEXT_WEEK = ("proxima", "próxima", "proxima semana", "próxima semana", "semana que vem", "next")
PERIOD_ALIASES = {"": "semana", "semana": "semana", "week": "semana", "mes": "mes", "mês": "mes", "month": "mes", "ano": "ano", "year": "ano"}



def top_size() -> int:
    """Top 5 no chat, como nos rankings."""
    return 5


def site_link(path: str) -> str:
    """Final das mensagens: o link da lista completa em /lancamentos/<tipo> (vazio sem SITE_URL)."""
    return f" | lista completa: {config.site_url.rstrip('/')}/{path}" if config.site_url else ""


class Releases(Cog):
    """Lançamentos

    Lançamentos e os mais bem avaliados de jogos, filmes e animes
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot
        self.igdb_api = IGDB(client_id=config.client_id, secret=config.secret)
        self.tmdb_api = TMDB(key=config.tmdb_key)
        self.gamerpower_api = GamerPower()
        self.promo_api = Promo(config.promo_url) if config.promo_url else None
        self.anilist_api = AniList()
        self.mcu_api = MCU()
        self.fortnite_api = Fortnite()
        self.fortnite_cache = (0.0, "", [])

    async def component_teardown(self) -> None:
        await self.igdb_api.close()
        await self.tmdb_api.close()
        await self.gamerpower_api.close()
        if self.promo_api:
            await self.promo_api.close()
        await self.anilist_api.close()
        await self.mcu_api.close()
        await self.fortnite_api.close()

    @staticmethod
    def now() -> datetime:
        return datetime.now(ZoneInfo(config.timezone))

    @classmethod
    def this_week(cls, *, offset: int = 0) -> tuple[datetime, datetime]:
        """Segunda a domingo da semana atual (offset=1: a que vem), no fuso do bot."""
        today = cls.now().replace(hour=0, minute=0, second=0, microsecond=0)
        monday = today - timedelta(days=today.weekday()) + timedelta(weeks=offset)
        return monday, monday + timedelta(days=7)

    @staticmethod
    def week_offset(when: str) -> int | None:
        """"" ou "essa" -> 0; "proxima" -> 1; qualquer outra coisa -> None."""
        when = " ".join(when.lower().split())
        if when in ("", "essa", "esta", "atual", "semana"):
            return 0
        if when in NEXT_WEEK:
            return 1
        return None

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

    @helper("veja os jogos que lançam nesta semana (ou na próxima)")
    @usage("para usar: %jogos <proxima>")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["lancamentosjogos"])
    async def jogos(self, ctx: Context, *, when: str = "") -> None:
        offset = self.week_offset(when)
        if offset is None:
            return await ctx.reply(f"para usar: {ctx.prefix}jogos (esta semana) ou {ctx.prefix}jogos proxima")
        week = "da semana que vem" if offset else "da semana"
        start, end = self.this_week(offset=offset)
        games = await self.igdb_api.releases(start=int(start.timestamp()), end=int(end.timestamp()), limit=top_size())
        if not games:
            return await ctx.reply(f"não achei nenhum lançamento de jogo {'na semana que vem' if offset else 'nesta semana'}")
        entries = " | ".join(f"{game['name']} ({self.day(game['first_release_date'])})" for game in games)
        return await ctx.reply(f"lançamentos {week}: {entries} 🎮{site_link('lancamentos/jogos' + ('?semana=proxima' if offset else ''))}")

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
        return await ctx.reply(f"jogos mais bem avaliados {label}: {entries} 🏆{site_link('lancamentos/topjogos' + ('' if period == 'semana' else f'?periodo={period}'))}")


    @staticmethod
    def movie_day(release_date: str) -> str:
        return f"{release_date[8:10]}/{release_date[5:7]}" if release_date else "?"

    @helper("veja os filmes que estreiam nos cinemas do Brasil nesta semana (ou na próxima)")
    @usage("para usar: %filmes <proxima>")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["estreias", "lancamentosfilmes"])
    async def filmes(self, ctx: Context, *, when: str = "") -> None:
        if not config.tmdb_key:
            return await ctx.reply(NOT_CONFIGURED)
        offset = self.week_offset(when)
        if offset is None:
            return await ctx.reply(f"para usar: {ctx.prefix}filmes (esta semana) ou {ctx.prefix}filmes proxima")
        week = "da semana que vem" if offset else "da semana"
        start, end = self.this_week(offset=offset)
        movies = await self.tmdb_api.releases(start=start.date(), end=(end - timedelta(days=1)).date(), limit=top_size())
        if not movies:
            return await ctx.reply(f"não achei nenhuma estreia nos cinemas {'na semana que vem' if offset else 'nesta semana'}")
        entries = " | ".join(f"{movie['title']} ({self.movie_day(movie.get('release_date'))})" for movie in movies)
        return await ctx.reply(f"estreias {week} nos cinemas: {entries} 🎬{site_link('lancamentos/filmes' + ('?semana=proxima' if offset else ''))}")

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
        return await ctx.reply(f"filmes mais bem avaliados {label}: {entries} 🏆{site_link('lancamentos/topfilmes' + ('' if period == 'semana' else f'?periodo={period}'))}")


    @staticmethod
    def free_game(game: dict, show_store: bool = True) -> str:
        name, store = GamerPower.split_title(game.get("title", "?"))
        details = [store] if store and show_store else []
        worth = game.get("worth") or ""
        if worth.startswith("$"):
            details.append(f"US$ {worth[1:].replace('.', ',')}")
        end = game.get("end_date") or ""
        if end[:4].isdigit():
            details.append(f"até {end[8:10]}/{end[5:7]}")
        return f"{name} ({', '.join(details)})" if details else name

    @helper("veja os jogos que estão de graça agora na Steam, na Epic, na GOG...")
    @usage("para usar: %jogosgratis <steam|epic|gog|itch|pc|celular|console|todos>")
    @examples(
        ("%jogosgratis", "os jogos de graça agora"),
        ("%jogosgratis epic", "só os da Epic (também: steam, gog, itch, celular, console)"),
    )
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["gratis", "grátis", "jogosgrátis", "jogosgratuitos", "freegames"])
    async def jogosgratis(self, ctx: Context, *, platform: str = "") -> None:
        platform = platform.strip().lower()
        if platform not in PLATFORMS:
            return await ctx.reply(f"para usar: {ctx.prefix}jogosgratis <steam|epic|gog|itch|pc|celular|console|todos>")
        query, label = PLATFORMS[platform]
        games = await self.gamerpower_api.giveaways(query, limit=top_size())
        where = f" na {label}" if label in ("Steam", "Epic", "GOG") else f" no {label}" if label else ""
        if not games:
            return await ctx.reply(f"não tem nenhum jogo de graça{where} agora")
        single_store = platform in ("steam", "epic", "gog", "itch")
        entries = " | ".join(self.free_game(game, show_store=not single_store) for game in games)
        return await ctx.reply(f"jogos de graça{where} agora: {entries} 🎁{site_link('gratis' + (f'?loja={platform}' if platform in ('steam', 'epic', 'gog', 'itch', 'celular', 'console') else ''))}")

    @helper("veja a oferta de tecnologia e games mais recente do canal de promoções (só no canal do dono do bot)")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["oferta", "promocao", "promoção"])
    async def promo(self, ctx: Context) -> None:
        if ctx.channel.name != config.dev:
            return None
        channel_url = config.promo_channel_url
        offer = await self.promo_api.current() if self.promo_api else None
        if not offer:
            if not channel_url:
                return None
            return await ctx.reply(f"ofertas de tecnologia e games com link de afiliado: {channel_url}")
        price = f" por R$ {offer['preco']}" if offer.get("preco") else ""
        more = offer.get("canal_url") or channel_url
        # link curto do site de ofertas (conta o clique da live); sem ele, o post do canal
        link = offer.get("link") or offer["post_url"]
        return await ctx.reply(f"🔥 {offer['titulo']}{price}: {link} | mais ofertas: {more}")


    @staticmethod
    def anime_title(anime: dict) -> str:
        return anime["title"].get("english") or anime["title"]["romaji"]

    @helper("veja nota, episódios e gêneros de um anime")
    @usage("para usar: %anime <nome do anime>")
    @cooldown(rate=3, per=15, bucket=Bucket.member)
    @command()
    async def anime(self, ctx: Context, *, name: str = "") -> None:
        if not name.strip():
            return await ctx.reply(f"para usar: {ctx.prefix}anime <nome do anime>")
        anime = await self.anilist_api.search(name.strip())
        if not anime:
            return await ctx.reply("não achei esse anime")
        header = ", ".join(str(x) for x in (anime.get("format"), anime.get("seasonYear")) if x)
        parts = [f"{self.anime_title(anime)}" + (f" ({header})" if header else "")]
        parts.append(f"nota {anime['averageScore']}/100" if anime.get("averageScore") else "sem nota ainda")
        status = STATUS.get(anime.get("status"), "")
        airing = anime.get("nextAiringEpisode")
        if airing:
            days = max(0, round((airing["airingAt"] - self.now().timestamp()) / 86400))
            when = "hoje" if days == 0 else "amanhã" if days == 1 else f"em {days} dias"
            status += f", ep. {airing['episode']} {when}"
        elif anime.get("episodes"):
            status += f", {anime['episodes']} episódios"
        if status:
            parts.append(status)
        genres = ", ".join(GENRES.get(g, g.lower()) for g in anime.get("genres", [])[:3])
        if genres:
            parts.append(genres)
        return await ctx.reply(" | ".join(parts) + f" | {anime['siteUrl']}")

    @helper("veja os animes mais bem avaliados da temporada, do ano ou de todos os tempos")
    @usage("para usar: %topanime <temporada|ano|geral>")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["topanimes", "rankanime"])
    async def topanime(self, ctx: Context, *, period: str = "") -> None:
        period = period.strip().lower()
        now = self.now()
        if period in ("", "temporada", "season", "atual"):
            label, kwargs = "da temporada", {"season": season_of(now.month), "year": now.year, "min_popularity": 1000}
        elif period in ("ano", "year"):
            label, kwargs = "do ano", {"year": now.year, "min_popularity": 5000}
        elif period in ("geral", "todos", "sempre", "historia", "história"):
            label, kwargs = "de todos os tempos", {"min_popularity": 50000}
        else:
            return await ctx.reply(f"para usar: {ctx.prefix}topanime <temporada|ano|geral>")
        animes = await self.anilist_api.top(**kwargs, limit=top_size())
        if not animes:
            return await ctx.reply(f"ainda não tem animes avaliados o suficiente {label}")
        entries = " | ".join(
            f"{i}º {self.anime_title(a)} ({a['averageScore']})" for i, a in enumerate(animes, start=1)
        )
        path = "lancamentos/animes" + ("" if label == "da temporada" else f"?periodo={'ano' if label == 'do ano' else 'geral'}")
        return await ctx.reply(f"animes mais bem avaliados {label}: {entries} 🏆{site_link(path)}")


    async def mcu_title(self, production: dict) -> str:
        """Título em português pelo TMDB (se a chave estiver configurada), senão o original."""
        tv = production.get("type") != "Movie"
        if config.tmdb_key and production.get("id"):
            title = await self.tmdb_api.title(production["id"], tv=tv)
            if title:
                return title
        return production.get("title", "?")

    @staticmethod
    def countdown(days: int) -> str:
        return "estreia hoje" if days <= 0 else "estreia amanhã" if days == 1 else f"faltam {days} dias"

    @helper("veja quanto falta para o próximo filme ou série da Marvel")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["mcu", "vingadores"])
    async def marvel(self, ctx: Context) -> None:
        data = await self.mcu_api.next()
        if not data.get("title"):
            return await ctx.reply("não achei a próxima estreia da Marvel")
        kind = "filme" if data.get("type") == "Movie" else "série"
        date = data.get("release_date", "")
        day = f" ({date[8:10]}/{date[5:7]}/{date[:4]})" if len(date) >= 10 else ""
        reply = f"próximo {kind} da Marvel: {await self.mcu_title(data)}{day}, {self.countdown(data.get('days_until', 0))} 🦸"
        following = data.get("following_production") or {}
        if following.get("title"):
            kind = "filme" if following.get("type") == "Movie" else "série"
            reply += f" | depois: {await self.mcu_title(following)} ({kind}), em {following.get('days_until')} dias"
        return await ctx.reply(reply)

    async def fortnite_shop(self) -> tuple[str, list[dict]]:
        """A loja muda uma vez por dia (21h de Brasília): guarda a resposta por 10 minutos."""
        fetched, day, offers = self.fortnite_cache
        if not offers or time.monotonic() - fetched > 600:
            day, offers = await self.fortnite_api.shop()
            self.fortnite_cache = (time.monotonic(), day, offers)
        return day, offers

    @staticmethod
    def fortnite_offer(offer: dict, with_end: bool = False) -> str:
        price = vbucks(offer["preco"])
        if offer["preco_normal"] > offer["preco"]:
            price += ", de " + f"{offer['preco_normal']:,}".replace(",", ".")
        if with_end and offer["sai"][:4].isdigit():
            price += f", até {offer['sai'][8:10]}/{offer['sai'][5:7]}"
        return f"{offer['nome']} ({price})"

    @helper("veja os destaques da loja do Fortnite de hoje, ou procure se um item está à venda")
    @usage("para usar: %lojafortnite <nome do item>")
    @examples(
        ("%lojafortnite", "os itens que entraram na loja hoje"),
        ("%lojafortnite master chief", "procura um item: diz o preço e até quando fica"),
    )
    @cooldown(rate=2, per=20, bucket=Bucket.channel)
    @command(aliases=["fortnite", "lojafn", "fnloja", "itemshop", "fortniteshop"])
    async def lojafortnite(self, ctx: Context, *, name: str = "") -> None:
        from braybotinho.utils.convert import str_to_ascii

        day, offers = await self.fortnite_shop()
        if not offers:
            return await ctx.reply("não consegui ver a loja do Fortnite agora, tente de novo daqui a pouco")
        link = f" | loja completa: {config.site_url.rstrip('/')}/fortnite" if config.site_url else ""
        query = str_to_ascii(" ".join(name.lower().split()))
        if query:
            found = [o for o in offers if query in str_to_ascii(o["nome"].lower())]
            found.sort(key=lambda o: (str_to_ascii(o["nome"].lower()) != query, -o["ordem"]))
            if not found:
                return await ctx.reply(f"{name.strip()} não está na loja do Fortnite hoje (ela muda às 21h){link}")
            if len(found) == 1 or str_to_ascii(found[0]["nome"].lower()) == query:
                offer = found[0]
                return await ctx.reply(f"{self.fortnite_offer(offer, with_end=True)} está na loja, em {offer['secao']} 🛒{link}")
            entries = " | ".join(self.fortnite_offer(o) for o in found[:top_size()])
            more = f" e mais {len(found) - top_size()}" if len(found) > top_size() else ""
            return await ctx.reply(f"na loja agora: {entries}{more}{link}")
        new = [o for o in offers if o["entrou"] == day and o["grupo"] != "músicas"] or [o for o in offers if o["grupo"] != "músicas"]
        new.sort(key=lambda o: (o["grupo"] != "skins", -o["ordem"]))
        entries = " | ".join(self.fortnite_offer(o) for o in new[:top_size()])
        return await ctx.reply(f"loja do Fortnite hoje ({len(offers)} itens), novidades: {entries} 🛒{link}")


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Releases(bot))
