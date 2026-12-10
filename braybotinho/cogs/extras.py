# -*- coding: utf-8 -*-
import re
import unicodedata
from zoneinfo import ZoneInfo

from braybotinho import config
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Bucket, Cog, Context, cooldown, command, helper, usage
from braybotinho.services.brasilapi import BrasilAPI
from braybotinho.services.deezer import Deezer
from braybotinho.services.dicionario_aberto import DicionarioAberto
from braybotinho.services.mcstatus import MinecraftStatus
from braybotinho.services.steam import Steam
from braybotinho.services.footballdata import FootballData, find_team, team_name
from braybotinho.services.sportsdb import SportsDB
from braybotinho.services.wikipedia import Wikipedia
from braybotinho.utils.moon import moon
from braybotinho.utils.time import datetime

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

    Futebol, música, Wikipédia, dicionário, DDD, lua, Steam e Minecraft
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot
        self.sportsdb_api = SportsDB()
        self.deezer_api = Deezer()
        self.wikipedia_api = Wikipedia(contact=config.bot_contact)
        self.football_api = FootballData(key=config.football_data_key)
        self.dictionary_api = DicionarioAberto()
        self.brasil_api = BrasilAPI()
        self.steam_api = Steam()
        self.minecraft_api = MinecraftStatus()

    async def component_teardown(self) -> None:
        await self.sportsdb_api.close()
        await self.deezer_api.close()
        await self.wikipedia_api.close()
        await self.football_api.close()
        await self.dictionary_api.close()
        await self.brasil_api.close()
        await self.steam_api.close()
        await self.minecraft_api.close()

    @staticmethod
    def today():
        return datetime.now(ZoneInfo(config.timezone)).date()

    async def brasileirao_sportsdb(self, ctx: Context) -> None:
        """Sem a chave do football-data: só o top 5, pela chave de teste da TheSportsDB."""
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

    @helper("veja o topo (ou a zona de rebaixamento) da tabela do Brasileirão")
    @usage("para usar: %brasileirao <z4>")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["brasileirão", "tabela", "seriea", "sériea"])
    async def brasileirao(self, ctx: Context, *, option: str = "") -> None:
        option = option.strip().lower()
        if option not in ("", "z4", "rebaixamento", "zona", "top", "g4"):
            return await ctx.reply(f"para usar: {ctx.prefix}brasileirao (topo) ou {ctx.prefix}brasileirao z4")
        if not config.football_data_key:
            if option in ("z4", "rebaixamento", "zona"):
                return await ctx.reply("a zona de rebaixamento precisa da chave do football-data.org (FOOTBALL_DATA_KEY)")
            return await self.brasileirao_sportsdb(ctx)
        season, table = await self.football_api.standings()
        if not table:
            return await ctx.reply("não consegui ver a tabela do Brasileirão agora")
        year = (season.get("startDate") or "")[:4]
        bottom = option in ("z4", "rebaixamento", "zona")
        rows = table[-4:] if bottom else table[:5]
        entries = " | ".join(f"{row['position']}º {team_name(row['team'])} {row['points']} pts" for row in rows)
        finished = all(row["playedGames"] >= 38 for row in table)
        if bottom:
            title = f"Brasileirão {year}, {'rebaixados' if finished else 'zona de rebaixamento'} ⬇️"
        elif finished:
            title = f"Brasileirão {year} 🏆 {team_name(table[0]['team'])} campeão!"
        else:
            title = f"Brasileirão {year} (rodada {season.get('currentMatchday', '?')})"
        return await ctx.reply(f"{title} {entries} ⚽")

    def local_time(self, utc: str) -> datetime:
        return datetime.fromisoformat(utc.replace("Z", "+00:00")).astimezone(ZoneInfo(config.timezone))

    async def cup(self, ctx: Context, code: str, title: str) -> None:
        """Copas (Libertadores, Champions, Copa do Mundo): campeão, próximos jogos ou últimos resultados."""
        if not config.football_data_key:
            return await ctx.reply("esse comando precisa da chave do football-data.org (FOOTBALL_DATA_KEY)")
        matches = await self.football_api.matches(code)
        if not matches:
            return await ctx.reply(f"não consegui ver os jogos da {title} agora")
        start, end = matches[0]["utcDate"][:4], matches[-1]["utcDate"][:4]
        year = start if start == end else f"{start}/{end[2:]}"
        final = next((m for m in matches if m["stage"] == "FINAL" and m["status"] == "FINISHED"), None)
        if final and final["score"].get("winner") in ("HOME_TEAM", "AWAY_TEAM"):
            champion = final["homeTeam" if final["score"]["winner"] == "HOME_TEAM" else "awayTeam"]
            return await ctx.reply(
                f"🏆 {title} {year}: {team_name(champion)} campeão! Final: {self.score(final)} ({self.local_time(final['utcDate']):%d/%m}) ⚽"
            )
        now = datetime.now(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M")
        upcoming = [  # a API grátis demora a atualizar o status, então jogos que já começaram ficam de fora
            m for m in matches if m["status"] in ("SCHEDULED", "TIMED") and m["homeTeam"].get("name") and m["utcDate"][:16] > now
        ]
        if upcoming:
            stage = STAGES.get(upcoming[0]["stage"], upcoming[0]["stage"].replace("_", " ").lower())
            games = ", ".join(
                f"{team_name(m['homeTeam'])} x {team_name(m['awayTeam'])} ({self.local_time(m['utcDate']):%d/%m %H:%M})"
                for m in upcoming[:3]
            )
            return await ctx.reply(f"{title} {year}, {stage} | próximos: {games} ⚽")
        finished = [m for m in matches if m["status"] == "FINISHED"]
        if not finished:
            return await ctx.reply(f"a {title} ainda não começou")
        stage = STAGES.get(finished[-1]["stage"], finished[-1]["stage"].replace("_", " ").lower())
        games = ", ".join(self.score(m) for m in finished[-3:])
        return await ctx.reply(f"{title} {year}, {stage} | últimos: {games} ⚽")

    @staticmethod
    def score(match: dict) -> str:
        full = match["score"]["fullTime"]
        penalties = match["score"].get("penalties") or {}
        home, away = full["home"], full["away"]
        if penalties.get("home") is not None:  # o fullTime da API já soma os pênaltis
            home, away = home - penalties["home"], away - penalties["away"]
            extra = f" ({penalties['home']}x{penalties['away']} nos pênaltis)"
        else:
            extra = ""
        return f"{team_name(match['homeTeam'])} {home}x{away} {team_name(match['awayTeam'])}{extra}"

    @helper("veja o campeão, os próximos jogos ou os últimos resultados da Libertadores")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["liberta", "copalibertadores"])
    async def libertadores(self, ctx: Context) -> None:
        return await self.cup(ctx, "CLI", "Libertadores")

    @helper("veja o campeão, os próximos jogos ou os últimos resultados da Champions League")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["championsleague", "ucl", "ligadoscampeoes"])
    async def champions(self, ctx: Context) -> None:
        return await self.cup(ctx, "CL", "Champions League")

    @helper("veja o topo da tabela de um campeonato europeu")
    @usage("para usar: %liga <premier|laliga|seriea|bundesliga|ligue1|portugal|eredivisie|champions>")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["campeonato", "tabelaeuropa"])
    async def liga(self, ctx: Context, *, name: str = "") -> None:
        if not config.football_data_key:
            return await ctx.reply("esse comando precisa da chave do football-data.org (FOOTBALL_DATA_KEY)")
        key = re.sub(r"[^a-z0-9]", "", plain(name))
        league = LEAGUES.get(key)
        if not league:
            options = "premier, laliga, seriea, bundesliga, ligue1, portugal, eredivisie, championship ou champions"
            return await ctx.reply(f"para usar: {ctx.prefix}liga <{options}> (o Brasileirão é o {ctx.prefix}brasileirao)")
        code, title = league
        season, table = await self.football_api.standings(code)
        if not table:
            return await ctx.reply(f"não consegui ver a tabela da {title} agora")
        entries = " | ".join(f"{row['position']}º {team_name(row['team'])} {row['points']} pts" for row in table[:5])
        finished = bool(season.get("winner")) or (season.get("endDate") or "9") < self.today().isoformat()
        start, end = (season.get("startDate") or "")[:4], (season.get("endDate") or "")[:4]
        years = start if start == end else f"{start}/{end[2:]}"
        status = f"🏆 {team_name(table[0]['team'])} campeão!" if finished else f"(rodada {season.get('currentMatchday', '?')})"
        return await ctx.reply(f"{title} {years} {status} {entries} ⚽")

    @staticmethod
    def result_for(match: dict, team_id: int) -> str:
        winner = match["score"].get("winner")
        if winner == "DRAW":
            return "D"
        home = match["homeTeam"]["id"] == team_id
        return "W" if (winner == "HOME_TEAM") == home else "L"

    @helper("veja posição, pontos, últimos jogos e o próximo jogo de um time do Brasileirão")
    @usage("para usar: %time <nome do time>")
    @cooldown(rate=2, per=20, bucket=Bucket.channel)
    @command(aliases=["clube", "meutime"])
    async def time(self, ctx: Context, *, name: str = "") -> None:
        if not config.football_data_key:
            return await ctx.reply("esse comando precisa da chave do football-data.org (FOOTBALL_DATA_KEY)")
        if not name.strip():
            return await ctx.reply(f"para usar: {ctx.prefix}time <nome do time>")
        season, table = await self.football_api.standings()
        row = find_team(table, name)
        if not row:
            return await ctx.reply("não achei esse time na Série A do Brasileirão")
        team = row["team"]
        parts = [
            f"{team_name(team)}: {row['position']}º lugar, {row['points']} pts em {row['playedGames']} jogos "
            f"({row['won']}V {row['draw']}E {row['lost']}D, saldo {row['goalDifference']:+d})".replace("saldo +0", "saldo 0")
        ]
        matches, upcoming = await self.football_api.team_matches(team["id"], limit=5)
        if matches:
            parts.append("últimos: " + "".join(FORM[self.result_for(m, team["id"])] for m in matches))
        if upcoming:
            home = upcoming["homeTeam"]["id"] == team["id"]
            rival = team_name(upcoming["awayTeam" if home else "homeTeam"])
            start = datetime.fromisoformat(upcoming["utcDate"].replace("Z", "+00:00")).astimezone(ZoneInfo(config.timezone))
            parts.append(f"próximo: {'x' if home else '@'} {rival}, {start:%d/%m %H:%M}")
        return await ctx.reply(" | ".join(parts) + " ⚽")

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

    @helper("veja o significado de uma palavra em português")
    @usage("para usar: %significado <palavra>")
    @cooldown(rate=2, per=10, bucket=Bucket.member)
    @command(aliases=["dicionario", "dicionário", "definicao", "definição", "def"])
    async def significado(self, ctx: Context, *, word: str = "") -> None:
        word = word.strip()
        if not word:
            return await ctx.reply(f"para usar: {ctx.prefix}significado <palavra>")
        entry = await self.dictionary_api.define(word)
        if not entry:
            return await ctx.reply("não achei essa palavra no dicionário")
        meanings = " | ".join(f"{i}. {meaning}" for i, meaning in enumerate(entry["meanings"], start=1))
        word_class = f" ({entry['class']})" if entry["class"] else ""
        return await ctx.reply(shorten(f"📚 {entry['word']}{word_class}: {meanings}", 400))

    @helper("veja de que estado e de quais cidades é um DDD")
    @usage("para usar: %ddd <número>")
    @cooldown(rate=2, per=10, bucket=Bucket.member)
    @command()
    async def ddd(self, ctx: Context, code: str = "") -> None:
        code = code.strip().lstrip("0").strip("()")
        if not (code.isdigit() and len(code) == 2):
            return await ctx.reply(f"para usar: {ctx.prefix}ddd <número com 2 dígitos>, por exemplo {ctx.prefix}ddd 11")
        data = await self.brasil_api.ddd(code)
        if not data or not data.get("cities"):
            return await ctx.reply(f"o DDD {code} não existe")
        cities = [pretty_city(city) for city in data["cities"]]
        capital = CAPITALS.get(data["state"])
        if capital in cities:  # a capital primeiro, o resto em ordem alfabética
            cities.remove(capital)
            cities = [capital] + sorted(cities, key=plain)
        else:
            cities.sort(key=plain)
        shown = ", ".join(cities[:6]) + ("..." if len(cities) > 6 else "")
        plural = "cidade" if len(cities) == 1 else "cidades"
        return await ctx.reply(f"☎️ DDD {code}: {STATES.get(data['state'], data['state'])}, {len(cities)} {plural} ({shown})")

    @helper("veja a fase da lua hoje")
    @cooldown(rate=1, per=10, bucket=Bucket.channel)
    @command(aliases=["fasedalua", "luacheia"])
    async def lua(self, ctx: Context) -> None:
        now = datetime.now(ZoneInfo(config.timezone))
        info = moon(now)
        def days(value: float) -> str:
            value = round(value)
            return "hoje" if value == 0 else "amanhã" if value == 1 else f"em {value} dias"
        if info["phase"] == "lua cheia":
            extra = f"a próxima lua nova é {days(info['to_new'])}"
        else:
            extra = f"a próxima lua cheia é {days(info['to_full'])}"
        return await ctx.reply(f"{info['emoji']} hoje é {info['phase']}, com {info['illumination']}% iluminada; {extra}")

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
    @usage("para usar: %mc <endereço do servidor> <bedrock>")
    @cooldown(rate=2, per=10, bucket=Bucket.member)
    @command(aliases=["minecraft", "servidormc"])
    async def mc(self, ctx: Context, host: str = "", edition: str = "") -> None:
        host = host.strip().lower()
        if not host or not re.fullmatch(r"[a-z0-9.-]+(:\d{1,5})?", host):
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


STAGES = {
    "FINAL": "final", "THIRD_PLACE": "disputa do 3º lugar", "SEMI_FINALS": "semifinal", "QUARTER_FINALS": "quartas de final",
    "LAST_16": "oitavas de final", "ROUND_OF_16": "oitavas de final", "LAST_32": "16 avos de final",
    "PLAYOFFS": "playoffs", "PLAY_OFFS": "playoffs", "PRELIMINARY_ROUND": "fase preliminar",
    "QUALIFICATION": "eliminatórias", "QUALIFICATION_ROUND_1": "eliminatórias", "QUALIFICATION_ROUND_2": "eliminatórias",
    "QUALIFICATION_ROUND_3": "eliminatórias", "ROUND_1": "1ª fase", "ROUND_2": "2ª fase", "ROUND_3": "3ª fase",
    "GROUP_STAGE": "fase de grupos", "LEAGUE_STAGE": "fase de liga", "REGULAR_SEASON": "temporada regular",
}
LEAGUES = {
    "premier": ("PL", "Premier League"), "premierleague": ("PL", "Premier League"), "inglaterra": ("PL", "Premier League"),
    "ingles": ("PL", "Premier League"),
    "laliga": ("PD", "La Liga"), "liga": ("PD", "La Liga"), "espanha": ("PD", "La Liga"), "espanhol": ("PD", "La Liga"),
    "seriea": ("SA", "Serie A"), "italia": ("SA", "Serie A"), "italiano": ("SA", "Serie A"), "calcio": ("SA", "Serie A"),
    "bundesliga": ("BL1", "Bundesliga"), "alemanha": ("BL1", "Bundesliga"), "alemao": ("BL1", "Bundesliga"),
    "ligue1": ("FL1", "Ligue 1"), "franca": ("FL1", "Ligue 1"), "frances": ("FL1", "Ligue 1"),
    "portugal": ("PPL", "Liga Portugal"), "portugues": ("PPL", "Liga Portugal"), "ligaportugal": ("PPL", "Liga Portugal"),
    "eredivisie": ("DED", "Eredivisie"), "holanda": ("DED", "Eredivisie"), "holandes": ("DED", "Eredivisie"),
    "championship": ("ELC", "Championship"),
    "champions": ("CL", "Champions League"), "ucl": ("CL", "Champions League"), "championsleague": ("CL", "Champions League"),
}
STATES = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia", "CE": "Ceará", "DF": "Distrito Federal",
    "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul",
    "MG": "Minas Gerais", "PA": "Pará", "PB": "Paraíba", "PR": "Paraná", "PE": "Pernambuco", "PI": "Piauí",
    "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte", "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima",
    "SC": "Santa Catarina", "SP": "São Paulo", "SE": "Sergipe", "TO": "Tocantins",
}
CAPITALS = {
    "AC": "Rio Branco", "AL": "Maceió", "AP": "Macapá", "AM": "Manaus", "BA": "Salvador", "CE": "Fortaleza", "DF": "Brasília",
    "ES": "Vitória", "GO": "Goiânia", "MA": "São Luís", "MT": "Cuiabá", "MS": "Campo Grande", "MG": "Belo Horizonte",
    "PA": "Belém", "PB": "João Pessoa", "PR": "Curitiba", "PE": "Recife", "PI": "Teresina", "RJ": "Rio de Janeiro",
    "RN": "Natal", "RS": "Porto Alegre", "RO": "Porto Velho", "RR": "Boa Vista", "SC": "Florianópolis", "SP": "São Paulo",
    "SE": "Aracaju", "TO": "Palmas",
}
LOWERCASE = {"de", "da", "do", "das", "dos", "e", "d"}


def plain(text: str) -> str:
    """Sem acentos, para ordenar em ordem alfabética (Açailândia antes de Aldeias Altas)."""
    return unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()


def pretty_city(name: str) -> str:
    """"SÃO JOÃO DE MERITI" -> "São João de Meriti"."""
    words = name.lower().split()
    return " ".join(word if i and word in LOWERCASE else word.capitalize() for i, word in enumerate(words))


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Extras(bot))
