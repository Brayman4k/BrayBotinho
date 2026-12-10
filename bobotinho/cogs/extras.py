# -*- coding: utf-8 -*-
from zoneinfo import ZoneInfo

from bobotinho import config
from bobotinho.bot import Bobotinho
from bobotinho.ext.commands import Bucket, Cog, Context, cooldown, command, helper, usage
from bobotinho.services.deezer import Deezer
from bobotinho.services.sportsdb import SportsDB
from bobotinho.services.wikipedia import Wikipedia
from bobotinho.utils.time import datetime

FORM = {"W": "✅", "D": "➖", "L": "❌"}
NO_CONTACT = "esse comando ainda não foi configurado neste bot (falta o BOT_CONTACT no .env)"
WIKI_LIMIT = 330  # caracteres do resumo, para a mensagem caber no chat com o link


def shorten(text: str, limit: int = WIKI_LIMIT) -> str:
    """Corta no fim da última frase que cabe (ou na última palavra, com reticências)."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    end = cut.rfind(". ")
    if end > limit // 2:
        return cut[: end + 1]
    return cut[: cut.rfind(" ")].rstrip(",;:") + "…"


class Extras(Cog):
    """Extras

    Futebol, música e Wikipédia
    """

    def __init__(self, bot: Bobotinho) -> None:
        self.bot = bot
        self.sportsdb_api = SportsDB()
        self.deezer_api = Deezer()
        self.wikipedia_api = Wikipedia(contact=config.bot_contact)

    async def component_teardown(self) -> None:
        await self.sportsdb_api.close()
        await self.deezer_api.close()
        await self.wikipedia_api.close()

    @staticmethod
    def today():
        return datetime.now(ZoneInfo(config.timezone)).date()

    @helper("veja o topo da tabela do Brasileirão")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["brasileirão", "tabela", "seriea", "sériea"])
    async def brasileirao(self, ctx: Context) -> None:
        season = self.today().year
        table = await self.sportsdb_api.table(season)
        if not table:  # entre o fim de um campeonato e o começo do outro
            season -= 1
            table = await self.sportsdb_api.table(season)
        if not table:
            return await ctx.reply("não consegui ver a tabela do Brasileirão agora")
        entries = " | ".join(
            f"{team['intRank']}º {team['strTeam']} {team['intPoints']} pts "
            f"({''.join(FORM.get(result, '') for result in (team.get('strForm') or ''))})"
            for team in table[:5]
        )
        leader = table[0]
        finished = all(team.get("intPlayed") == "38" for team in table[:5])
        status = f" 🏆 {leader['strTeam']} campeão!" if finished else f" (rodada {leader.get('intPlayed', '?')})"
        return await ctx.reply(f"Brasileirão {season}{status} {entries} ⚽")

    @helper("veja as músicas mais tocadas no Brasil agora (Deezer)")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["topmúsicas", "rankmusicas", "hits", "paradas"])
    async def topmusicas(self, ctx: Context) -> None:
        tracks = await self.deezer_api.chart(limit=5)
        if not tracks:
            return await ctx.reply("não consegui ver as mais tocadas agora")
        entries = " | ".join(
            f"{i}º {track['title']} - {track['artist']['name']}" for i, track in enumerate(tracks, start=1)
        )
        return await ctx.reply(f"mais tocadas no Brasil: {entries} 🎶")

    @helper("procure uma música: artista, álbum, duração e link para ouvir")
    @usage("para usar: %musica <nome da música ou artista>")
    @cooldown(rate=3, per=15, bucket=Bucket.member)
    @command(aliases=["música", "song", "som"])
    async def musica(self, ctx: Context, *, query: str = "") -> None:
        if not query.strip():
            return await ctx.reply(f"para usar: {ctx.prefix}musica <nome da música ou artista>")
        track = await self.deezer_api.search(query.strip())
        if not track:
            return await ctx.reply("não achei essa música")
        minutes, seconds = divmod(int(track.get("duration") or 0), 60)
        album = (track.get("album") or {}).get("title")
        parts = [f"{track['title']} - {track['artist']['name']}"]
        if album and album != track["title"]:
            parts.append(f"álbum: {album}")
        parts.append(f"{minutes}:{seconds:02d}")
        return await ctx.reply(" | ".join(parts) + f" 🎵 https://www.deezer.com/track/{track['id']}")

    @helper("veja o resumo de um assunto na Wikipédia")
    @usage("para usar: %wiki <assunto>")
    @cooldown(rate=3, per=15, bucket=Bucket.member)
    @command(aliases=["wikipedia", "wikipédia", "oque", "oqueé"])
    async def wiki(self, ctx: Context, *, query: str = "") -> None:
        if not config.bot_contact:
            return await ctx.reply(NO_CONTACT)
        if not query.strip():
            return await ctx.reply(f"para usar: {ctx.prefix}wiki <assunto>")
        page = await self.wikipedia_api.summary(query.strip())
        if not page or not page["extract"]:
            return await ctx.reply("não achei nada sobre isso na Wikipédia")
        if page["ambiguous"]:
            return await ctx.reply(f'"{page["title"]}" pode ser várias coisas, seja mais específico: {page["url"]}')
        return await ctx.reply(f"{shorten(page['extract'])} 📖 {page['url']}")

    @helper("descubra algo que aconteceu num dia como hoje na história")
    @cooldown(rate=2, per=20, bucket=Bucket.member)
    @command(aliases=["nestedia", "hojenahistoria", "hojenahistória", "historia", "história"])
    async def hoje(self, ctx: Context) -> None:
        if not config.bot_contact:
            return await ctx.reply(NO_CONTACT)
        today = self.today()
        event = await self.wikipedia_api.on_this_day(today)
        if not event:
            return await ctx.reply("não achei nada que aconteceu num dia como hoje")
        return await ctx.reply(f"📅 em {today:%d/%m}/{event['year']}: {shorten(event['text'], 400)}")


async def setup(bot: Bobotinho) -> None:
    await bot.add_component(Extras(bot))
