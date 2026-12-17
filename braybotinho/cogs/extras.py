# -*- coding: utf-8 -*-
import asyncio
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from braybotinho import config
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Bucket, Cog, Context, cooldown, command, examples, helper, routine, usage
from braybotinho.models import dbd_snapshot
from braybotinho.services import dbd
from braybotinho.services.deezer import Deezer
from braybotinho.services.henrikdev import HenrikDev, NotFound, day_start, parse_riot_id, tracker_link, week_start
from braybotinho.services.mcstatus import MinecraftStatus
from braybotinho.services.steam import Steam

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


# listas oficiais da conta Deezer Charts (deezer.com/profile/637006841): chave -> id da playlist
CHARTS = {
    "brasil": 1111141961, "mundo": 3155776842, "eua": 1313621735, "uk": 1111142221, "japao": 1362508955,
    "coreia": 1362510315, "portugal": 1362519755, "argentina": 1279119721, "mexico": 1111142361, "chile": 1279119121,
    "colombia": 1116188451, "peru": 1362518525, "espanha": 1116190041, "franca": 1109890291, "alemanha": 1111143121,
    "italia": 1116187241, "canada": 1652248171, "australia": 1313616925, "holanda": 1266971851, "turquia": 1116189071,
    "mulheres": 13578432881, "mulheres mundo": 13562522521,
    "2025": 14590090081, "2026": 16009387203, "mundo 2025": 14575176963,
}
CHART_NAMES = {
    "mundo": "mundo", "eua": "EUA", "uk": "Reino Unido", "japao": "Japão", "coreia": "Coreia do Sul",
    "portugal": "Portugal", "argentina": "Argentina", "mexico": "México", "chile": "Chile", "colombia": "Colômbia",
    "peru": "Peru", "espanha": "Espanha", "franca": "França", "alemanha": "Alemanha", "italia": "Itália",
    "canada": "Canadá", "australia": "Austrália", "holanda": "Holanda", "turquia": "Turquia",
}
CHART_TITLES = {
    "mundo": "no mundo", "eua": "nos EUA", "uk": "no Reino Unido", "japao": "no Japão", "mexico": "no México",
    "chile": "no Chile", "peru": "no Peru", "canada": "no Canadá", "coreia": "na Coreia do Sul", "portugal": "em Portugal",
    "argentina": "na Argentina", "colombia": "na Colômbia", "espanha": "na Espanha", "franca": "na França",
    "alemanha": "na Alemanha", "italia": "na Itália", "australia": "na Austrália", "holanda": "na Holanda",
    "turquia": "na Turquia", "mulheres": "no Brasil, de artistas mulheres",
    "mulheres mundo": "no mundo, de artistas mulheres", "2025": "no Brasil em 2025", "2026": "no Brasil em 2026",
    "mundo 2025": "no mundo em 2025",
}
CHART_ALIASES = {
    "global": "mundo", "world": "mundo", "mundial": "mundo", "br": "brasil", "usa": "eua", "estados unidos": "eua",
    "us": "eua", "inglaterra": "uk", "reino unido": "uk", "japan": "japao", "coreia do sul": "coreia", "korea": "coreia",
    "kpop": "coreia", "pt": "portugal", "france": "franca", "germany": "alemanha", "spain": "espanha",
    "mulher": "mulheres", "women": "mulheres", "mundo mulheres": "mulheres mundo", "2025 mundo": "mundo 2025",
    "brasil 2025": "2025", "brasil 2026": "2026", "países": "paises",
}


def chart_key(option: str) -> str:
    """"Japão" -> "japao", "Estados Unidos" -> "eua", "" -> ""."""
    key = " ".join(unicodedata.normalize("NFD", option.lower()).encode("ascii", "ignore").decode().split())
    return CHART_ALIASES.get(key, key)


def parse_mc_server(host: str, edition: str = "") -> str | None:
    """Endereço do servidor como fica salvo no canal ("mc.hypixel.net" ou "play.x.net bedrock"); None se for inválido."""
    host = host.strip().lower()
    if not re.fullmatch(r"[a-z0-9.-]+(:\d{1,5})?", host) or len(host) > 80:
        return None
    bedrock = edition.strip().lower() in ("bedrock", "be", "pe")
    return f"{host} bedrock" if bedrock else host


# %valorant: palavras que escolhem o que mostrar (no começo ou no fim, junto ou não do Riot ID)
VALORANT_VIEWS = {
    "semana": "semana", "semanal": "semana", "week": "semana",
    "kda": "desempenho", "kd": "desempenho", "hs": "desempenho", "hs%": "desempenho", "headshot": "desempenho",
    "stats": "desempenho", "desempenho": "desempenho",
}


def valorant_view(text: str) -> tuple[str, str]:
    """("nome#tag", "semana") a partir de "nome#tag semana", "semana nome#tag" ou só "semana"."""
    words = (text or "").split()
    if words and words[-1].lower() in VALORANT_VIEWS:
        return " ".join(words[:-1]), VALORANT_VIEWS[words[-1].lower()]
    if words and words[0].lower() in VALORANT_VIEWS:
        return " ".join(words[1:]), VALORANT_VIEWS[words[0].lower()]
    return (text or "").strip(), "geral"


WEEKDAYS = ("seg", "ter", "qua", "qui", "sex", "sáb", "dom")
DBD_VIEWS = {"hoje": "hoje", "dia": "hoje", "today": "hoje", "semana": "semana", "semanal": "semana", "week": "semana"}


def dbd_view(text: str) -> tuple[str, str]:
    """("perfil", "hoje") a partir de "perfil hoje", "hoje perfil" ou só "hoje"; sem palavra, "total"."""
    words = (text or "").split()
    if words and words[-1].lower() in DBD_VIEWS:
        return " ".join(words[:-1]), DBD_VIEWS[words[-1].lower()]
    if words and words[0].lower() in DBD_VIEWS:
        return " ".join(words[1:]), DBD_VIEWS[words[0].lower()]
    return (text or "").strip(), "total"


def decimal(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


def scoreline(score: dict) -> str:
    """"3 vitórias e 1 derrota, +38 RR"."""
    plural = lambda n, one, many: f"{n} {one if n == 1 else many}"
    line = f"{plural(score['wins'], 'vitória', 'vitórias')} e {plural(score['losses'], 'derrota', 'derrotas')}"
    if score["draws"]:
        line += f" ({plural(score['draws'], 'empate', 'empates')})"
    if score["rr"] is not None:
        line += f", {score['rr']:+d} RR"
    return line


class Extras(Cog):
    """Extras

    Música, Steam, Minecraft, Valorant e Dead by Daylight
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot
        self.deezer_api = Deezer()
        self.steam_api = Steam()
        self.minecraft_api = MinecraftStatus()
        self.valorant_api = HenrikDev(config.henrik_key, config.timezone)
        self.dbd_api = dbd.DeadByDaylight(config.steam_key)

    async def component_load(self) -> None:
        self.routine_dbd.start()

    async def component_teardown(self) -> None:
        await self.valorant_api.close()
        await self.dbd_api.close()
        self.routine_dbd.cancel()
        await self.deezer_api.close()
        await self.steam_api.close()
        await self.minecraft_api.close()

    @helper("veja as músicas mais tocadas agora no Brasil, no mundo ou em outro país (Deezer)")
    @usage("para usar: %topmusicas <mundo|país|mulheres|ano>, ex: %topmusicas mundo, %topmusicas japão, %topmusicas 2025")
    @examples(
        ("%topmusicas", "as mais tocadas no Brasil agora"),
        ("%topmusicas mundo", "as mais tocadas no mundo"),
        ("%topmusicas coreia", "de outro país (eua, japão, portugal, argentina, méxico, frança, uk...)"),
        ("%topmusicas mulheres", "as mais tocadas de artistas mulheres no Brasil (ou: mulheres mundo)"),
        ("%topmusicas 2025", "as mais tocadas do ano no Brasil (ou: mundo 2025)"),
        ("%topmusicas paises", "a lista de países"),
    )
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["topmúsicas", "rankmusicas", "hits", "paradas"])
    async def topmusicas(self, ctx: Context, *, option: str = "") -> None:
        key = chart_key(option)
        if key in ("paises", "pais", "lista"):
            return await ctx.reply("países do " + ctx.prefix + "topmusicas: " + ", ".join(CHART_NAMES.values()))
        if key and key not in CHARTS:
            return await ctx.reply(f"não tenho as mais tocadas de \"{option.strip()}\". Veja os países com {ctx.prefix}topmusicas paises")
        if key in ("", "brasil"):
            tracks, place = await self.deezer_api.chart(limit=5), "no Brasil"
        else:
            tracks, place = await self.deezer_api.playlist(CHARTS[key], limit=5), CHART_TITLES[key]
        if not tracks:
            return await ctx.reply("não consegui ver as mais tocadas agora")
        entries = " | ".join(
            f"{i}º {track['title']} - {track['artist']['name']}" for i, track in enumerate(tracks, start=1)
        )
        return await ctx.reply(f"mais tocadas {place}: {entries} 🎶")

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

    @helper("veja o preço de um jogo na Steam, em reais")
    @usage("para usar: %steam <nome do jogo>")
    @cooldown(rate=2, per=10, bucket=Bucket.member)
    @command(aliases=["preco", "preço"])
    async def steam(self, ctx: Context, *, game: str = "") -> None:
        game = game.strip()
        if not game:
            return await ctx.reply(f"para usar: {ctx.prefix}steam <nome do jogo>")
        found = await self.steam_api.search(game)
        if not found:
            return await ctx.reply("não achei esse jogo na Steam")
        price = found["price"]
        link = f"https://store.steampowered.com/app/{found['id']}"
        if not price:
            text = "não está à venda (ou ainda não foi lançado)"
        elif price.get("free"):
            text = "é de graça 🆓"
        elif price.get("discount_percent"):
            text = f"{price['final_formatted']} 🔥 -{price['discount_percent']}% (era {price['initial_formatted']})"
        else:
            text = price["final_formatted"]
        return await ctx.reply(f"🎮 {found['name']}: {text} {link}")

    @helper("veja se um servidor de Minecraft está online e quantos jogadores tem")
    @usage("para usar: %mc <endereço do servidor>, ex: %mc mc.hypixel.net (servidor Bedrock: %mc <endereço> bedrock)")
    @examples(
        ("%mc", "sem nada: o servidor do canal, salvo pelos moderadores com %setmc"),
        ("%mc mc.hypixel.net", "status de um servidor Java"),
        ("%mc play.cubecraft.net bedrock", "status de um servidor Bedrock"),
    )
    @cooldown(rate=2, per=10, bucket=Bucket.member)
    @command(aliases=["minecraft", "servidormc"])
    async def mc(self, ctx: Context, host: str = "", edition: str = "") -> None:
        if not host.strip():
            channel = self.bot.channels.get(ctx.channel.name)
            saved = channel.mc_server if channel else None
            if not saved:
                return await ctx.reply(
                    f"para usar: {ctx.prefix}mc <endereço do servidor>, por exemplo {ctx.prefix}mc mc.hypixel.net "
                    f"(os moderadores podem salvar o servidor do canal com {ctx.prefix}setmc)"
                )
            host, _, edition = saved.partition(" ")
        host = host.strip().lower()
        if not re.fullmatch(r"[a-z0-9.-]+(:\d{1,5})?", host):
            return await ctx.reply(f"para usar: {ctx.prefix}mc <endereço do servidor>, por exemplo {ctx.prefix}mc mc.hypixel.net")
        bedrock = edition.lower() in ("bedrock", "be", "pe")
        data = await self.minecraft_api.status(host, "bedrock" if bedrock else "java")
        if not data.get("online"):
            return await ctx.reply(f"⛏️ {host} está offline (ou não existe)")
        players = data.get("players") or {}
        version = ((data.get("version") or {}).get("name_clean") or (data.get("version") or {}).get("name") or "").strip()
        motd = " ".join(((data.get("motd") or {}).get("clean") or "").split())
        parts = [f"⛏️ {host} está online: {players.get('online', 0)}/{players.get('max', 0)} jogadores"]
        if version:
            parts.append(f"versão {shorten(version, 40)}")
        if motd:
            parts.append(shorten(motd, 120))
        return await ctx.reply(" | ".join(parts))

    @helper("moderadores: salve o servidor de Minecraft do canal, para todos verem com %mc")
    @usage("para usar: %setmc <endereço do servidor> (Bedrock: %setmc <endereço> bedrock; para remover: %setmc remover)")
    @examples(
        ("%setmc mc.meuservidor.com", "salva o servidor do canal: depois é só digitar %mc"),
        ("%setmc play.meuservidor.com bedrock", "salva um servidor Bedrock"),
        ("%setmc", "mostra o servidor salvo"),
        ("%setmc remover", "apaga o servidor salvo"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["savemc", "salvarmc", "setminecraft", "saveminecraft"])
    async def setmc(self, ctx: Context, host: str = "", edition: str = "") -> None:
        channel = self.bot.channels.get(ctx.channel.name)
        if not channel:
            return await ctx.reply("não consegui achar este canal, tente de novo daqui a pouco")
        host = host.strip().lower()
        if not host:
            if channel.mc_server:
                return await ctx.reply(f"o servidor do canal é {channel.mc_server} (veja com {ctx.prefix}mc)")
            return await ctx.reply(f"nenhum servidor salvo. Moderadores: {ctx.prefix}setmc <endereço do servidor>")
        author = ctx.author
        if not (getattr(author, "is_mod", False) or getattr(author, "is_broadcaster", False) or author.name == config.dev):
            return await ctx.reply("só os moderadores do canal podem trocar o servidor de Minecraft")
        if host in ("remover", "limpar", "apagar", "nenhum"):
            channel.mc_server = None
            channel.save()
            return await ctx.reply("o servidor de Minecraft do canal foi removido")
        server = parse_mc_server(host, edition)
        if not server:
            return await ctx.reply(f"esse endereço não parece de um servidor, ex: {ctx.prefix}setmc mc.hypixel.net")
        channel.mc_server = server
        channel.save()
        return await ctx.reply(f"servidor salvo: {channel.mc_server}! Agora qualquer um pode digitar {ctx.prefix}mc para ver se está online ⛏️")

    @helper("veja o rank do Valorant de alguém (ou do streamer), com o RR, o placar do dia, a semana e o K/D, KDA e HS%")
    @usage("para usar: %valorant <nome#tag> <semana|kda|hs>, ou sem o nome para o Riot ID salvo no canal (%setvalorant)")
    @examples(
        ("%valorant tisora#zzz", "rank, RR, vitórias e derrotas de hoje e a última competitiva"),
        ("%valorant", "o mesmo para o streamer, se o canal salvou o Riot ID com %setvalorant"),
        ("%valorant semana", "vitórias, derrotas e RR desde segunda-feira"),
        ("%valorant kda", "K/D, KDA, média por partida e HS% nas últimas 20 competitivas (o mesmo que %valorant hs)"),
        ("%valorant tisora#zzz semana", "a semana de outro jogador"),
    )
    @cooldown(rate=2, per=15, bucket=Bucket.member)
    @command(aliases=["valo", "val", "rankvalorant", "rankvalo"])
    async def valorant(self, ctx: Context, *, riot_id: str = "") -> None:
        await self.show_valorant(ctx, riot_id, saved="valorant_id", command="valorant")

    @helper("o mesmo do %valorant, para a conta secundária (smurf) do streamer salva com %setvalorantsmurf")
    @usage("para usar: %valorantsmurf <semana|kda|hs>, ou %valorantsmurf <nome#tag>")
    @examples(
        ("%valorantsmurf", "rank, RR, vitórias e derrotas de hoje e a última competitiva da smurf do streamer"),
        ("%valorantsmurf semana", "a semana da smurf"),
        ("%valorantsmurf kda", "K/D, KDA e HS% da smurf"),
    )
    @cooldown(rate=2, per=15, bucket=Bucket.member)
    @command(aliases=["valsmurf", "valosmurf"])
    async def valorantsmurf(self, ctx: Context, *, riot_id: str = "") -> None:
        await self.show_valorant(ctx, riot_id, saved="valorant_smurf_id", command="valorantsmurf")

    async def show_valorant(self, ctx: Context, riot_id: str, *, saved: str, command: str) -> None:
        """Responde o %valorant (ou o %valorantsmurf): `saved` é o campo do canal com o Riot ID salvo."""
        if not config.henrik_key:
            return await ctx.reply(f"o {ctx.prefix}{command} ainda não está ligado neste bot")
        riot_id, view = valorant_view(riot_id)
        channel = self.bot.channels.get(ctx.channel.name)
        riot_id = riot_id or (getattr(channel, saved, None) if channel else "") or ""
        if not riot_id:
            return await ctx.reply(f"para usar: {ctx.prefix}{command} nome#tag (os mods podem salvar o do streamer com {ctx.prefix}set{command} nome#tag)")
        parsed = parse_riot_id(riot_id)
        if not parsed:
            return await ctx.reply(f"use o Riot ID com a tag, ex: {ctx.prefix}{command} nome#tag (e depois semana, kda ou hs, se quiser)")
        name, tag = parsed
        self.valorant_api.key = config.henrik_key
        try:
            p = await self.valorant_api.profile(name, tag)
        except NotFound:
            return await ctx.reply(f"não achei {name}#{tag} no Valorant (confira o nome e a tag)")
        except Exception:
            return await ctx.reply("não consegui ver o rank do Valorant agora, tente de novo daqui a pouco")
        who = f"{p['name']}#{p['tag']}"
        rank = p["tier"]
        if rank != "sem rank":
            rank += f" com {p['rr']} RR"
            if p["last_change"] and view == "geral":
                rank += f" ({p['last_change']:+d} na última)"
        if p["leaderboard"]:
            rank += f", #{p['leaderboard']} do ranking"
        if view == "semana":
            week = scoreline(p["week"]) if p["week"] else "nenhuma competitiva desde segunda"
            parts = [f"{who} na semana (desde segunda): {week}", f"está {rank}"]
        elif view == "desempenho":
            perf = p["performance"]
            if not perf:
                return await ctx.reply(f"{who} não tem competitivas recentes para calcular o K/D e o HS%")
            games = perf["games"]
            recent = "na última competitiva" if games == 1 else f"nas últimas {games} competitivas"
            line = (f"{who} {recent}: K/D {decimal(perf['kd'])}, KDA {decimal(perf['kda'])} "
                    f"({perf['average']} por partida)")
            if perf["hs"] is not None:
                line += f", HS {perf['hs']}%"
            line += f", {round(100 * perf['wins'] / games)}% de vitórias"
            parts = [line, f"está {rank}"]
        else:
            parts = [f"{who} está {rank}"]
            if p["today"]:
                parts.append(f"hoje: {scoreline(p['today'])}")
            if p["peak"] and p["peak"] != p["tier"] and p["peak"] != "sem rank":
                parts.append(f"maior rank: {p['peak']}")
            if m := p["match"]:
                where = f" em {m['map']}" if m["map"] else ""
                agent = f" de {m['agent']}" if m["agent"] else ""
                parts.append(f"última competitiva: {m['result']} {m['score']}{agent}{where} ({m['kda']})".replace("  ", " "))
        parts.append(tracker_link(p["name"], p["tag"]))
        return await ctx.reply(" | ".join(parts))

    @helper("salve o Riot ID do streamer para o %valorant mostrar o rank dele (só moderadores)")
    @usage("para usar: %setvalorant <nome#tag ou link do tracker.gg>, ou %setvalorant remover")
    @examples(
        ("%setvalorant nome#tag", "salva o Riot ID: depois é só digitar %valorant"),
        ("%setvalorant https://tracker.gg/valorant/profile/riot/nome%23tag/overview", "também aceita o link do perfil no tracker.gg"),
        ("%setvalorant", "mostra o Riot ID salvo"),
        ("%setvalorant remover", "apaga o Riot ID salvo"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["savevalorant", "salvarvalorant", "setvalo"])
    async def setvalorant(self, ctx: Context, *, riot_id: str = "") -> None:
        await self.save_valorant(ctx, riot_id, saved="valorant_id", command="valorant", what="o Riot ID do canal")

    @helper("salve o Riot ID da conta secundária (smurf) do streamer para o %valorantsmurf (só moderadores)")
    @usage("para usar: %setvalorantsmurf <nome#tag ou link do tracker.gg>, ou %setvalorantsmurf remover")
    @examples(
        ("%setvalorantsmurf nome#tag", "salva a smurf: depois é só digitar %valorantsmurf"),
        ("%setvalorantsmurf", "mostra a smurf salva"),
        ("%setvalorantsmurf remover", "apaga a smurf salva"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["setvalsmurf", "setvalosmurf", "setsmurf"])
    async def setvalorantsmurf(self, ctx: Context, *, riot_id: str = "") -> None:
        await self.save_valorant(ctx, riot_id, saved="valorant_smurf_id", command="valorantsmurf", what="o Riot ID da smurf")

    async def save_valorant(self, ctx: Context, riot_id: str, *, saved: str, command: str, what: str) -> None:
        """%setvalorant e %setvalorantsmurf: mostra, salva ou apaga o Riot ID guardado no campo `saved` do canal."""
        channel = self.bot.channels.get(ctx.channel.name)
        if not channel:
            return await ctx.reply("não consegui achar este canal, tente de novo daqui a pouco")
        riot_id = riot_id.strip()
        current = getattr(channel, saved, None)
        if not riot_id:
            if current:
                return await ctx.reply(f"{what} é {current} (veja com {ctx.prefix}{command})")
            return await ctx.reply(f"nenhum Riot ID salvo. Moderadores: {ctx.prefix}set{command} nome#tag")
        author = ctx.author
        if not (getattr(author, "is_mod", False) or getattr(author, "is_broadcaster", False) or author.name == config.dev):
            return await ctx.reply("só os moderadores do canal podem trocar o Riot ID")
        if riot_id.lower() in ("remover", "limpar", "apagar", "nenhum"):
            setattr(channel, saved, None)
            channel.save()
            return await ctx.reply(f"{what} foi removido")
        parsed = parse_riot_id(riot_id)
        if not parsed:
            return await ctx.reply(f"use o Riot ID com a tag, ex: {ctx.prefix}set{command} nome#tag")
        setattr(channel, saved, f"{parsed[0]}#{parsed[1]}")
        channel.save()
        return await ctx.reply(f"Riot ID salvo: {getattr(channel, saved)}! Agora qualquer um pode digitar {ctx.prefix}{command} para ver o rank")

    @helper("veja as 4 perks do santuário de segredos do Dead by Daylight desta semana e quando ele troca")
    @cooldown(rate=2, per=15, bucket=Bucket.member)
    @command(aliases=["santuário", "shrine", "dbdsantuario", "dbdshrine", "santuariodbd"])
    async def santuario(self, ctx: Context) -> None:
        try:
            shrine = await self.dbd_api.shrine()
        except Exception:
            return await ctx.reply("não consegui ver o santuário agora, tente daqui a pouco")
        if not shrine["perks"]:
            return await ctx.reply("o santuário desta semana ainda não apareceu, tente daqui a pouco")
        perks = " | ".join(
            f"{perk['name']} ({perk['character']})" if perk["character"] else perk["name"] for perk in shrine["perks"]
        )
        shards = {perk["shards"] for perk in shrine["perks"]}
        price = f", {dbd.number(shards.pop())} fragmentos cada" if len(shards) == 1 and 0 not in shards else ""
        when = ""
        if shrine["end"]:
            end = datetime.fromtimestamp(shrine["end"] + 1, ZoneInfo(config.timezone))
            when = f" (troca {WEEKDAYS[end.weekday()]} {end:%d/%m} às {end:%H}h)"
        return await ctx.reply(f"santuário de segredos{when}: {perks}{price} 🛐")

    @helper("veja as estatísticas do Dead by Daylight de alguém (ou do streamer), no total, hoje ou na semana. Só para quem joga na Steam, com o perfil público: Epic Games, PlayStation, Xbox e Switch não funcionam")
    @usage("para usar: %dbd <link ou nome do perfil da Steam> <hoje|semana>, ou sem o perfil para o salvo no canal (%setdbd)")
    @examples(
        ("%dbd", "fugas, sacrifícios, geradores e mais do streamer, se o canal salvou o perfil com %setdbd"),
        ("%dbd hoje", "o que o streamer fez no DBD hoje"),
        ("%dbd semana", "o que o streamer fez no DBD desde segunda-feira"),
        ("%dbd https://steamcommunity.com/id/nome/", "as estatísticas de outro perfil da Steam"),
    )
    @cooldown(rate=2, per=15, bucket=Bucket.member)
    @command(aliases=["deadbydaylight", "dbdstats"])
    async def dbd(self, ctx: Context, *, profile: str = "") -> None:
        profile, view = dbd_view(profile)
        channel = self.bot.channels.get(ctx.channel.name)
        profile = profile or (channel.dbd_steam_id if channel else "") or ""
        if not profile:
            return await ctx.reply(f"para usar: {ctx.prefix}dbd <link do perfil da Steam> (os mods podem salvar o do streamer com {ctx.prefix}setdbd)")
        self.dbd_api.steam_key = config.steam_key
        try:
            found = await self.dbd_api.profile(profile)
            if not found["public"]:
                return await ctx.reply(f"o perfil {found['name']} na Steam é privado, então as estatísticas não aparecem")
            raw, source = await self.dbd_api.stats(found["id"])
        except dbd.NotFound:
            return await ctx.reply("não achei as estatísticas desse perfil (o %dbd só funciona com Steam: o perfil precisa ser público e ter jogado DBD lá; Epic e console não aparecem)")
        except Exception:
            return await ctx.reply("não consegui ver as estatísticas do Dead by Daylight agora, tente de novo daqui a pouco")
        if source == "steam":
            dbd_snapshot.save(found["id"], raw)
        if view != "total":
            if source != "steam":
                return await ctx.reply(f"o {ctx.prefix}dbd {view} precisa da Steam, que não respondeu agora; tente de novo daqui a pouco")
            return await ctx.reply(self.dbd_period(found, raw, view))
        stats = dbd.summary(raw)
        killer, survivor = stats["killer"], stats["survivor"]
        parts = [f"{found['name']} no DBD: {dbd.number(stats['hours'])} h jogadas, {dbd.millions(stats['bloodpoints'])} de bloodpoints",
                 f"assassino: {dbd.number(killer['sacrificed'])} sacrifícios, {dbd.number(killer['killed'])} mortes, "
                 f"{dbd.number(killer['perfect'])} partidas perfeitas",
                 f"sobrevivente: {dbd.number(survivor['escaped'])} fugas ({dbd.number(survivor['hatch'])} pelo alçapão), "
                 f"{dbd.number(survivor['generators'])} geradores, {dbd.number(survivor['healed'])} curas, "
                 f"{dbd.number(survivor['perfect'])} partidas perfeitas"]
        if source != "steam" and stats["updated"]:
            when = datetime.fromtimestamp(stats["updated"], ZoneInfo(config.timezone)).strftime("%d/%m")
            parts.append(f"dados de {when}")
        return await ctx.reply(" | ".join(parts))

    def dbd_period(self, found: dict, raw: dict, view: str) -> str:
        """"Fulano no DBD hoje: ..." com a diferença entre agora e a foto do começo do período."""
        local_start = day_start(config.timezone) if view == "hoje" else week_start(config.timezone)
        label = "hoje" if view == "hoje" else "na semana (desde segunda)"
        start = local_start.astimezone(timezone.utc).replace(tzinfo=None)
        base = dbd_snapshot.baseline(found["id"], start)
        if not base:
            return f"{found['name']} no DBD {label}: ainda sem dados, o bot começou a acompanhar agora"
        taken_on, before, complete = base
        diff = dbd.difference(dbd.summary(raw), dbd.summary(before))
        since = ""
        if not complete:
            when = taken_on.replace(tzinfo=timezone.utc).astimezone(ZoneInfo(config.timezone))
            since = f" (contando desde {when:%d/%m às %Hh%M}, quando o bot começou a acompanhar)"
        killer, survivor = diff["killer"], diff["survivor"]
        if not any([diff["bloodpoints"], killer["sacrificed"], killer["killed"], survivor["escaped"], survivor["generators"], survivor["healed"]]):
            return f"{found['name']} não jogou DBD {label}{since}"
        plural = lambda n, one, many: f"{dbd.number(n)} {one if n == 1 else many}"
        parts = [f"{found['name']} no DBD {label}{since}"]
        if killer["sacrificed"] or killer["killed"] or killer["perfect"]:
            line = f"assassino: {plural(killer['sacrificed'], 'sacrifício', 'sacrifícios')}, {plural(killer['killed'], 'morte', 'mortes')}"
            if killer["perfect"]:
                line += f", {plural(killer['perfect'], 'partida perfeita', 'partidas perfeitas')}"
            parts.append(line)
        if survivor["escaped"] or survivor["generators"] or survivor["healed"]:
            line = (f"sobrevivente: {plural(survivor['escaped'], 'fuga', 'fugas')}, "
                    f"{plural(survivor['generators'], 'gerador', 'geradores')}, {plural(survivor['healed'], 'cura', 'curas')}")
            if survivor["perfect"]:
                line += f", {plural(survivor['perfect'], 'partida perfeita', 'partidas perfeitas')}"
            parts.append(line)
        extra = f"+{dbd.millions(diff['bloodpoints'])} de bloodpoints"
        if diff["hours"] >= 0.1:
            hours = f"{diff['hours']:.1f}".replace(".", ",")
            extra += f", {hours} h jogadas"
        parts.append(extra)
        return " | ".join(parts)

    @routine(delta=timedelta(minutes=15), wait_first=True)
    async def routine_dbd(self) -> None:
        await self.snapshot_dbd_profiles()

    async def snapshot_dbd_profiles(self) -> None:
        """Guarda a foto dos números dos perfis salvos nos canais (e dos já acompanhados), para o hoje e a semana."""
        if not config.steam_key:
            return
        self.dbd_api.steam_key = config.steam_key
        ids = {c.dbd_steam_id for c in self.bot.channels.values() if getattr(c, "dbd_steam_id", None)}
        ids |= set(dbd_snapshot.tracked())
        for steam_id in ids:
            try:
                dbd_snapshot.save(steam_id, await self.dbd_api.steam_stats(steam_id))
            except Exception:
                continue
            await asyncio.sleep(1)

    @helper("salve o perfil da Steam do streamer para o %dbd mostrar as estatísticas dele (só moderadores). Só funciona com Steam e perfil público, não com Epic Games nem console")
    @usage("para usar: %setdbd <link ou nome do perfil da Steam>, ou %setdbd remover")
    @examples(
        ("%setdbd https://steamcommunity.com/id/nome/", "salva o perfil: depois é só digitar %dbd"),
        ("%setdbd", "mostra o perfil salvo"),
        ("%setdbd remover", "apaga o perfil salvo"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["savedbd", "salvardbd"])
    async def setdbd(self, ctx: Context, *, profile: str = "") -> None:
        channel = self.bot.channels.get(ctx.channel.name)
        if not channel:
            return await ctx.reply("não consegui achar este canal, tente de novo daqui a pouco")
        profile = profile.strip()
        if not profile:
            if channel.dbd_steam_id:
                return await ctx.reply(f"o perfil salvo é steamcommunity.com/profiles/{channel.dbd_steam_id} (veja com {ctx.prefix}dbd)")
            return await ctx.reply(f"nenhum perfil salvo. Moderadores: {ctx.prefix}setdbd <link do perfil da Steam>")
        author = ctx.author
        if not (getattr(author, "is_mod", False) or getattr(author, "is_broadcaster", False) or author.name == config.dev):
            return await ctx.reply("só os moderadores do canal podem trocar o perfil")
        if profile.lower() in ("remover", "limpar", "apagar", "nenhum"):
            channel.dbd_steam_id = None
            channel.save()
            return await ctx.reply("o perfil do Dead by Daylight foi removido")
        try:
            found = await self.dbd_api.profile(profile)
        except dbd.NotFound:
            return await ctx.reply("não achei esse perfil na Steam (mande o link, ex: steamcommunity.com/id/nome)")
        except Exception:
            return await ctx.reply("não consegui falar com a Steam agora, tente de novo daqui a pouco")
        channel.dbd_steam_id = found["id"]
        channel.save()
        warning = " (o perfil está privado: deixe-o público na Steam para as estatísticas aparecerem)" if not found["public"] else ""
        return await ctx.reply(f"perfil salvo: {found['name']}! Agora qualquer um pode digitar {ctx.prefix}dbd{warning}")

async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Extras(bot))
