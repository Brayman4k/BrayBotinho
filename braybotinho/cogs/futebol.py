# -*- coding: utf-8 -*-
import re
import unicodedata
from zoneinfo import ZoneInfo
from braybotinho import config
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Bucket, Cog, Context, cooldown, command, examples, helper, usage
from braybotinho.services.footballdata import FootballData, find_team, team_name
from braybotinho.services.sportsdb import SportsDB
from braybotinho.utils.time import datetime

CLEAR_WORDS = ("remover", "limpar", "apagar", "nenhum", "nenhuma")
FORM = {"W": "✅", "D": "➖", "L": "❌"}


class Futebol(Cog):
    """Futebol

    Tabela do Brasileirão, das ligas e das copas, e como anda o seu time
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot
        self.sportsdb_api = SportsDB()
        self.football_api = FootballData(key=config.football_data_key)

    async def component_teardown(self) -> None:
        await self.sportsdb_api.close()
        await self.football_api.close()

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
    @examples(
        ("%brasileirao", "o topo da tabela"),
        ("%brasileirao z4", "a zona de rebaixamento"),
    )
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
    @examples(
        ("%liga premier", "o topo da Premier League"),
        ("%liga laliga", "o topo do Campeonato Espanhol"),
    )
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

    @helper("salve o seu time do coração: depois é só digitar %time sem nada")
    @usage("para usar: %saveteam <nome do time>, ex: %saveteam flamengo (para remover: %saveteam remover)")
    @examples(
        ("%saveteam corinthians", "salva o seu time (aceita apelidos, como mengão, galo, verdão)"),
        ("%saveteam", "mostra o time que você salvou"),
        ("%saveteam remover", "apaga o time salvo"),
        ("%time", "depois de salvar: mostra como está o seu time"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["setteam", "settime", "savetime", "salvartime", "definirtime"])
    async def saveteam(self, ctx: Context, *, name: str = "") -> None:
        name = " ".join(name.split())
        if name.lower() in CLEAR_WORDS:
            ctx.user.update_settings(clear="team")
            return await ctx.reply("seu time foi removido")
        if not name:
            team = ctx.user.settings.team if ctx.user.settings else None
            if team:
                return await ctx.reply(f"seu time salvo é o {team} (para trocar: {ctx.prefix}saveteam <time>, para remover: {ctx.prefix}saveteam remover)")
            return await ctx.reply(f"para usar: {ctx.prefix}saveteam <nome do time>, ex: {ctx.prefix}saveteam flamengo")
        if len(name) > 40:
            return await ctx.reply("esse nome de time é muito comprido")
        if config.football_data_key:
            # confere o time na tabela e salva o nome certinho ("mengão" -> "Flamengo")
            try:
                _, table = await self.football_api.standings()
            except Exception:
                table = None
            if table is not None:
                row = find_team(table, name)
                if not row:
                    return await ctx.reply("não achei esse time na Série A do Brasileirão")
                name = team_name(row["team"])
        ctx.user.update_settings(team=name)
        return await ctx.reply(f"time salvo: {name}! Agora é só digitar {ctx.prefix}time para ver como ele está ⚽")

    @helper("veja posição, pontos, últimos jogos e o próximo jogo de um time do Brasileirão")
    @usage("para usar: %time <nome do time> (ou salve o seu com %saveteam e digite só %time)")
    @examples(
        ("%time palmeiras", "como está um time"),
        ("%time galo", "também aceita apelidos e siglas"),
        ("%time", "sem nada: o seu time salvo com %saveteam"),
    )
    @cooldown(rate=2, per=20, bucket=Bucket.channel)
    @command(aliases=["clube", "meutime"])
    async def time(self, ctx: Context, *, name: str = "") -> None:
        if not config.football_data_key:
            return await ctx.reply("esse comando precisa da chave do football-data.org (FOOTBALL_DATA_KEY)")
        name = name.strip() or (ctx.user.settings.team if ctx.user and ctx.user.settings else "") or ""
        if not name:
            return await ctx.reply(f"para usar: {ctx.prefix}time <nome do time> (ou salve o seu com {ctx.prefix}saveteam <time>)")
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


def plain(text: str) -> str:
    """Sem acentos, para ordenar em ordem alfabética (Açailândia antes de Aldeias Altas)."""
    return unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Futebol(bot))
