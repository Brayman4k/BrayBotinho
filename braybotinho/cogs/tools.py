# -*- coding: utf-8 -*-
import random
import re

from braybotinho import config
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Bucket, Cog, Context, cooldown, command, examples, helper, routine, usage
from braybotinho.models.reminder import ScheduledReminder
from braybotinho.services.ai import AIUnavailable, AskAI, blocked
from braybotinho.services.brasilapi import BrasilAPI
from braybotinho.services.currency import Currency
from braybotinho.services.ibge import DECADES, IBGE, plain
from braybotinho.services.jolpica import Jolpica, race_name, session_start
from braybotinho.services.math import Math
from braybotinho.services.open_meteo import OpenMeteo
from braybotinho.services.pokeapi import PokeAPI
from braybotinho.services.seventv import SevenTV, emote_url, pick
from braybotinho.services.translator import Translator
from braybotinho.services.weather import Weather
from braybotinho.services.wit_ai import WitAI
from braybotinho.utils.convert import json_to_dict
from braybotinho.utils.languages import language_code, languages_list
from braybotinho.utils.when import parse_datetime, parse_duration
from datetime import date, timezone
from zoneinfo import ZoneInfo

from braybotinho.utils.time import datetime, timeago, timedelta

AFKs = json_to_dict("braybotinho//data//afk.json")
# lembretes agendados que atrasaram mais que isso (bot fora do ar, canal desligado...) viram
# lembretes comuns, entregues na próxima vez que a pessoa falar no chat
SCHEDULED_LATE_LIMIT = timedelta(hours=1)
RAFK_WINDOW = timedelta(minutes=2)
WEEKDAYS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]


def forecast_emoji(condition: str) -> str:
    """Emoji para a descrição do CPTEC ("Chuva", "Pancadas de Chuva à Tarde", "Predomínio de Sol"...)."""
    text = plain(condition)
    for words, emoji in (
        (("tempestade",), "⛈️"), (("neve", "geada"), "❄️"), (("nevoeiro",), "🌫️"),
        (("pancada", "chuva", "chuvisco", "chuvoso"), "🌧️"), (("parcialmente", "variacao", "instavel"), "⛅"),
        (("nublado", "encoberto"), "☁️"), (("sol", "claro"), "☀️"),
    ):
        if any(word in text for word in words):
            return emoji
    return "🌡️"


def math_expression(text: str) -> str:
    """Do jeito brasileiro para o math.js: "12,50 x 3" -> "12.50 * 3", "15% de 200" -> "15% * 200", "para" -> "to"."""
    text = text.strip().replace("×", "*").replace("÷", "/").replace("²", "^2").replace("³", "^3")
    if not re.search(r"[a-z]\s*\(", text, flags=re.I):  # numa função, a vírgula separa argumentos: max(1,2)
        text = re.sub(r"(?<=\d),(?=\d)", ".", text)  # vírgula decimal: 12,50
    text = re.sub(r"(?<=[\d)\s])x(?=[\s\d(])", "*", text, flags=re.I)  # 3 x 4
    text = re.sub(r"%\s*(de|do|da|of)\b", "% *", text, flags=re.I)
    text = re.sub(r"\s+(para|pra|em)\s+(?=[a-zA-Z])", " to ", text, flags=re.I)
    text = re.sub(r"\braiz(\s*quadrada)?(\s+de)?\s*\(", "sqrt(", text, flags=re.I)
    text = re.sub(r"\braiz(\s*quadrada)?\s+de\s+([\d.]+)", r"sqrt(\2)", text, flags=re.I)
    return text


# conversão de tempo feita aqui mesmo, em português: "2 horas para minutos", "90 min em horas", "1h30 em segundos",
# "2:30:15 para segundos" e "5400 segundos para horas" (que também mostra o tempo por extenso, "1h30min")
TIME_UNITS = {
    "d": 86400, "dia": 86400, "dias": 86400, "day": 86400, "days": 86400,
    "h": 3600, "hr": 3600, "hrs": 3600, "hora": 3600, "horas": 3600, "hour": 3600, "hours": 3600,
    "m": 60, "min": 60, "mins": 60, "minuto": 60, "minutos": 60, "minute": 60, "minutes": 60,
    "s": 1, "seg": 1, "segs": 1, "segundo": 1, "segundos": 1, "sec": 1, "second": 1, "seconds": 1,
}
TIME_NAMES = {86400: ("dia", "dias"), 3600: ("hora", "horas"), 60: ("minuto", "minutos"), 1: ("segundo", "segundos")}
_NUMBER = r"\d+(?:[.,]\d+)?"
_UNIT = "|".join(sorted(TIME_UNITS, key=len, reverse=True))
_END = r"(?![a-zà-ú])"  # fim da unidade: "1h30" não tem espaço entre o "h" e o 30
_PART = rf"({_NUMBER})\s*({_UNIT}){_END}"
TIME_PATTERN = re.compile(
    rf"^\s*(?P<amount>(?:{_NUMBER}\s*(?:{_UNIT}){_END}(?:\s*(?:e|,)?\s*)?)+?(?:\s*{_NUMBER})?|\d+:\d{{1,2}}(?::\d{{1,2}})?)"
    rf"\s+(?:para|pra|em|to|in)\s+(?P<target>{_UNIT})\s*$",
    flags=re.I,
)


def time_seconds(amount: str) -> float | None:
    """ "1h30" -> 5400, "2 horas e 15 minutos" -> 8100, "2:30" -> 9000 (horas:minutos), "1:02:03" -> 3723."""
    amount = amount.strip().lower()
    if ":" in amount:
        parts = [int(p) for p in amount.split(":")]
        return sum(value * unit for value, unit in zip(parts, (3600, 60, 1)))
    pairs = re.findall(_PART, amount, flags=re.I)
    if not pairs:
        return None
    total = sum(float(number.replace(",", ".")) * TIME_UNITS[unit] for number, unit in pairs)
    # "1h30": o número solto no fim é da unidade seguinte (minutos depois de horas, segundos depois de minutos)
    rest = re.sub(_PART, "", amount, flags=re.I).replace(" e ", " ").strip(" ,e")
    if rest:
        if not re.fullmatch(_NUMBER, rest):
            return None
        last = TIME_UNITS[pairs[-1][1].lower()]
        if last == 1:
            return None
        total += float(rest.replace(",", ".")) * {86400: 3600, 3600: 60, 60: 1}[last]
    return total


def time_spelled(seconds: float) -> str:
    """5400 -> "1h30min", 3723 -> "1h02min03s", 45 -> "45s", 93784 -> "1d02h03min04s"."""
    seconds = round(seconds)
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes, secs = divmod(rest, 60)
    parts = [(days, "d"), (hours, "h"), (minutes, "min"), (secs, "s")]
    while parts and not parts[0][0]:
        parts.pop(0)
    while len(parts) > 1 and not parts[-1][0]:
        parts.pop()
    if not parts:
        return "0s"
    return "".join(f"{value}{unit}" if n == 0 else f"{value:02d}{unit}" for n, (value, unit) in enumerate(parts))


def convert_time(text: str) -> str | None:
    """A resposta do %math para uma conversão de tempo, ou None se o texto não for uma."""
    match = TIME_PATTERN.match(text)
    if not match:
        return None
    seconds = time_seconds(match["amount"])
    if seconds is None:
        return None
    unit = TIME_UNITS[match["target"].lower()]
    value = round(seconds / unit, 4)
    shown = f"{value:,.4f}".rstrip("0").rstrip(".").replace(",", "_").replace(".", ",").replace("_", ".")
    singular, plural = TIME_NAMES[unit]
    answer = f"{shown} {singular if value == 1 else plural}"
    spelled = time_spelled(seconds)
    if seconds >= 60 and spelled != f"{shown}{ {86400: 'd', 3600: 'h', 60: 'min', 1: 's'}[unit] }".replace(" ", ""):
        answer += f" ({spelled})"
    return answer


def math_result(result: str) -> str:
    """Infinito, NaN e ponto decimal à brasileira ("6.214 mi" -> "6,214 mi")."""
    result = result.replace("Infinity", "infinito").replace("NaN", "🤯")
    return re.sub(r"(?<=\d)\.(?=\d)", ",", result)


class Tools(Cog):
    """Utilitários

    Comandos úteis com ferramentas para facilitar e agilizar sua vida
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot
        self.returned_afk: dict[str, dict] = {}
        self.bot.listeners.insert(1, self.listener_afk)
        self.bot.listeners.insert(2, self.listener_remind)
        self.currency_api = Currency(key=config.currency_key)
        self.math_api = Math()
        self.translator_api = Translator()
        self.seventv_api = SevenTV()
        self.weather_api = Weather(key=config.weather_key)
        self.open_meteo_api = OpenMeteo()
        self.poke_api = PokeAPI()
        self.brasil_api = BrasilAPI()
        self.f1_api = Jolpica()
        self.ibge_api = IBGE()
        self.witai_api = WitAI(key_duration=config.witai_duration_key, key_datetime=config.witai_datetime_key)
        self.ai_api = AskAI(
            groq_key=config.groq_key, groq_model=config.groq_model,
            gemini_key=config.gemini_key, gemini_model=config.gemini_model,
        )

    async def component_load(self) -> None:
        self.routine_remind.start()

    async def component_teardown(self) -> None:
        await self.poke_api.close()
        await self.brasil_api.close()
        await self.f1_api.close()
        await self.ibge_api.close()
        await self.currency_api.close()
        await self.math_api.close()
        await self.translator_api.close()
        await self.seventv_api.close()
        await self.weather_api.close()
        await self.open_meteo_api.close()
        await self.witai_api.close()
        await self.ai_api.close()
        self.routine_remind.cancel()

    async def listener_afk(self, ctx: Context) -> bool:
        if not self.bot.is_enabled(ctx, "afk"):
            return False
        if ctx.command:
            return False
        if not ctx.user or not ctx.user.status or ctx.user.status.online:
            return False
        delta = timeago(ctx.user.status.updated_on).humanize(short=True)
        action = [afk for afk in AFKs if afk["alias"] == ctx.user.status.alias][0]["returned"]
        await ctx.reply(f"você {action}: {ctx.user.status.message} (há {delta})")
        # guardado em memória por 2 minutos para o %rafk
        self.returned_afk[ctx.user.id] = {
            "alias": ctx.user.status.alias,
            "message": ctx.user.status.message,
            "since": ctx.user.status.updated_on,
            "returned_on": datetime.utcnow(),
        }
        ctx.user.update_status(online=True)
        return True

    async def listener_remind(self, ctx: Context) -> bool:
        if not self.bot.is_enabled(ctx, "remind"):
            return False
        if ctx.command:
            return False
        if not ctx.user or not ctx.user.reminders:
            return False
        if ctx.user.settings and not ctx.user.settings.mention:
            return False
        remind = ctx.user.reminders[0]
        if ctx.author.id == remind.user_id:
            twitch_user = ctx.author
        else:
            twitch_user = await self.bot.fetch_user(id=remind.user_id)
        mention = "você" if twitch_user.id == ctx.author.id else f"@{twitch_user.name}"
        content = remind.message or ""
        delta = timeago(remind.created_on).humanize(short=True)
        ctx.response = await ctx.reply(f"{mention} deixou um lembrete: {content} (há {delta})")
        ctx.user.remove_reminder()
        return True

    @staticmethod
    def holiday_note(holiday: dict) -> str:
        weekday = holiday["weekday"]
        if weekday in ("terça-feira", "quinta-feira"):
            return ", dá pra emendar 👀"
        if weekday in ("segunda-feira", "sexta-feira"):
            return ", fim de semana prolongado 😎"
        if weekday in ("sábado", "domingo"):
            return ", cai no fim de semana 😔"
        return ""

    @helper("faça uma pergunta simples e a IA do bot responde em poucas palavras")
    @usage("para usar: %pergunta <sua pergunta>")
    @examples(
        ("%pergunta qual a capital da Austrália?", "conhecimentos gerais"),
        ("%p quantos ossos tem o corpo humano?", "atalho curto"),
        ("%? o que é um buraco negro?", "outro atalho"),
    )
    @cooldown(rate=1, per=20, bucket=Bucket.member)
    @command(aliases=["duvida", "dúvida", "pesquisa", "p", "?"])
    async def pergunta(self, ctx: Context, *, question: str = "") -> None:
        question = question.strip()
        if not question:
            return await ctx.reply(f"para usar: {ctx.prefix}pergunta <sua pergunta>, ex.: {ctx.prefix}pergunta qual a capital da Austrália?")
        if not self.ai_api.configured:
            return await ctx.reply("as perguntas com IA ainda não foram ligadas neste bot")
        if blocked(question):
            return await ctx.reply("prefiro não responder essa 🤐")
        try:
            answer = await self.ai_api.ask(question, today=datetime.now(ZoneInfo(config.timezone)).date())
        except AIUnavailable:
            return await ctx.reply("a IA está descansando agora (limite gratuito atingido), tente de novo daqui a pouco 😴")
        if not answer or blocked(answer):
            return await ctx.reply("prefiro não responder essa 🤐")
        return await ctx.reply(answer)

    @helper("veja quanto falta para o próximo feriado nacional")
    @cooldown(rate=1, per=10, bucket=Bucket.channel)
    @command(aliases=["feriados", "proximoferiado", "próximoferiado"])
    async def feriado(self, ctx: Context) -> None:
        today = datetime.now(ZoneInfo(config.timezone)).date()
        holidays = await self.brasil_api.next_holidays(today, limit=3)
        if not holidays:
            return await ctx.reply("não consegui ver os próximos feriados agora")
        first, *others = holidays
        emoji = {"Natal": "🎄", "Carnaval": "🎉", "Confraternização mundial": "🎆", "Páscoa": "🐰"}.get(first["name"], "📅")
        days = (first["date"] - today).days
        when = "é hoje" if days == 0 else "é amanhã" if days == 1 else f"faltam {days} dias"
        reply = f"próximo feriado: {first['name']} {emoji} ({first['date']:%d/%m}, {first['weekday']}), {when}{self.holiday_note(first)}"
        if others:
            reply += " | depois: " + ", ".join(f"{h['name']} ({h['date']:%d/%m})" for h in others)
        return await ctx.reply(reply)

    @staticmethod
    def thousands(number: int) -> str:
        return f"{number:,}".replace(",", ".")

    @helper("veja quantas pessoas no Brasil têm um nome e quando ele bombou (Censo 2010 do IBGE)")
    @usage("para usar: %nome <nome>")
    @cooldown(rate=3, per=15, bucket=Bucket.member)
    @command(aliases=["nomes"])
    async def nome(self, ctx: Context, *, name: str = "") -> None:
        name = name.split()[0] if name.split() else ""
        if not name:
            return await ctx.reply(f"para usar: {ctx.prefix}nome <nome>")
        data = await self.ibge_api.name(name)
        if not data:
            return await ctx.reply("ninguém no Brasil tinha esse nome no Censo 2010 (ou menos de 20 pessoas) 🤔")
        # o nome como a pessoa escreveu (com acento), se for o mesmo que o IBGE achou
        shown = name.title() if not name.isascii() and plain(name) == plain(data["name"]) else data["name"]
        reply = (
            f"{shown}: {self.thousands(data['total'])} pessoas no Brasil, "
            f"bombou nos {data['peak']} ({self.thousands(data['peak_count'])} registros)"
        ).replace("nos antes de", "antes de")
        known = data["men"] + data["women"]
        if known:
            men = round(100 * data["men"] / known)
            reply += f" | {men}% homens, {100 - men}% mulheres"
        return await ctx.reply(reply + " 📊")

    @helper("veja os nomes mais comuns do Brasil, no geral ou de uma década (Censo 2010 do IBGE)")
    @usage("para usar: %topnomes <década> <homens|mulheres>, ex: %topnomes 1990 mulheres")
    @examples(
        ("%topnomes", "os nomes mais comuns do Brasil"),
        ("%topnomes 1990 mulheres", "os nomes de mulher mais comuns nos anos 90"),
        ("%topnomes homens", "só os nomes de homem"),
    )
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["ranknomes"])
    async def topnomes(self, ctx: Context, *, options: str = "") -> None:
        decade = sex = None
        for word in options.lower().split():
            digits = word.strip("s'")
            if digits.isdigit():
                year = int(digits)
                year = year + 1900 if year < 100 and year >= 30 else year + 2000 if year < 100 else year
                if year not in DECADES:
                    return await ctx.reply("a década tem que ser de 1930 a 2000 (ex.: 1990, 90, anos90)")
                decade = year
            elif word.startswith("anos") and word[4:].isdigit():
                year = int(word[4:])
                decade = year + 1900 if 30 <= year < 100 else year + 2000 if year < 100 else year
                if decade not in DECADES:
                    return await ctx.reply("a década tem que ser de 1930 a 2000 (ex.: 1990, 90, anos90)")
            elif word in ("homens", "homem", "masculino", "m", "meninos"):
                sex = "m"
            elif word in ("mulheres", "mulher", "feminino", "f", "meninas"):
                sex = "f"
            else:
                return await ctx.reply(f"para usar: {ctx.prefix}topnomes <década> <homens|mulheres>")
        ranking = await self.ibge_api.ranking(decade, sex)
        if not ranking:
            return await ctx.reply("não consegui ver o ranking de nomes agora")
        decade_name = f"anos {str(decade)[2:] if decade != 2000 else '2000'}" if decade else ""
        if sex == "m":
            who = " de homens" + (f" nascidos nos {decade_name}" if decade else "")
        elif sex == "f":
            who = " de mulheres" + (f" nascidas nos {decade_name}" if decade else "")
        else:
            who = f" de quem nasceu nos {decade_name}" if decade else ""
        when = ""
        entries = " | ".join(f"{i}º {name} ({self.thousands(count)})" for i, (name, count) in enumerate(ranking[:5], start=1))
        return await ctx.reply(f"nomes mais comuns{who}{when}: {entries} 📊")

    @helper("Fórmula 1: próxima corrida, classificação de pilotos e equipes ou o pódio da última")
    @usage("para usar: %f1 <proxima|pilotos|equipes|ultima>")
    @examples(
        ("%f1", "a próxima corrida"),
        ("%f1 pilotos", "a classificação de pilotos"),
        ("%f1 equipes", "a classificação de equipes"),
        ("%f1 ultima", "o pódio da última corrida"),
    )
    @cooldown(rate=1, per=15, bucket=Bucket.channel)
    @command(aliases=["formula1", "fórmula1"])
    async def f1(self, ctx: Context, *, option: str = "") -> None:
        option = option.strip().lower()
        tz = ZoneInfo(config.timezone)
        if option in ("pilotos", "tabela", "classificacao", "classificação", "campeonato"):
            season, standings = await self.f1_api.driver_standings(limit=5)
            if not standings:
                return await ctx.reply("a classificação ainda não saiu")
            entries = " | ".join(
                f"{s['position']}º {s['Driver']['familyName']} ({s['Constructors'][0]['name']}) {s['points']} pts" for s in standings
            )
            return await ctx.reply(f"F1 {season}, pilotos: {entries} 🏎️")
        if option in ("equipes", "construtores", "times"):
            season, standings = await self.f1_api.constructor_standings(limit=5)
            if not standings:
                return await ctx.reply("a classificação ainda não saiu")
            entries = " | ".join(f"{s['position']}º {s['Constructor']['name']} {s['points']} pts" for s in standings)
            return await ctx.reply(f"F1 {season}, equipes: {entries} 🏎️")
        if option in ("ultima", "última", "resultado", "podio", "pódio"):
            race = await self.f1_api.last_results(limit=3)
            if not race:
                return await ctx.reply("ainda não teve corrida nesta temporada")
            medals = ("🥇", "🥈", "🥉")
            podium = " ".join(
                f"{medals[i]} {r['Driver']['familyName']} ({r['Constructor']['name']})" for i, r in enumerate(race["Results"][:3])
            )
            day = datetime.fromisoformat(race["date"])
            return await ctx.reply(f"{race_name(race)} {race['season']} ({day:%d/%m}): {podium}")
        if option not in ("", "proxima", "próxima", "corrida"):
            return await ctx.reply(f"para usar: {ctx.prefix}f1 <proxima|pilotos|equipes|ultima>")
        race = await self.f1_api.next_race()
        if not race:
            season, standings = await self.f1_api.driver_standings(limit=1)
            champion = ""
            if standings:
                leader = standings[0]
                champion = f" | campeão: {leader['Driver']['givenName']} {leader['Driver']['familyName']} ({leader['Constructors'][0]['name']}) 🏆"
            return await ctx.reply(f"a temporada {season} acabou e a próxima ainda não tem corridas marcadas{champion}")
        start = session_start(race).astimezone(tz)
        tz_label = " (Brasília)" if config.timezone == "America/Sao_Paulo" else ""
        place = f"{race['Circuit']['Location']['locality']}, {race['Circuit']['Location']['country']}"
        days = (start.date() - datetime.now(tz).date()).days
        when = "hoje" if days == 0 else "amanhã" if days == 1 else f"em {days} dias"
        reply = f"próxima corrida: {race_name(race)} ({place}), {start:%d/%m} às {start:%H:%M}{tz_label}, {when} 🏁"
        quali = session_start(race.get("Qualifying"))
        if quali:
            reply += f" | classificação: {quali.astimezone(tz):%d/%m %H:%M}"
        sprint = session_start(race.get("Sprint"))
        if sprint:
            reply += f" | sprint: {sprint.astimezone(tz):%d/%m %H:%M}"
        return await ctx.reply(reply)

    @helper("veja os dados de um Pokémon pelo nome ou número (sem nada: um aleatório)")
    @usage("para usar: %pokemon <nome|número>")
    @examples(
        ("%pokemon pikachu", "pelo nome"),
        ("%pokemon 25", "pelo número da Pokédex"),
        ("%pokemon", "sem nada: um aleatório"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["pokémon", "pokedex", "pokédex", "dex"])
    async def pokemon(self, ctx: Context, *, query: str = "") -> None:
        poke = await self.poke_api.info(query)
        if not poke:
            return await ctx.reply("não achei esse Pokémon, confere o nome (em inglês, como no jogo) ou o número")
        types = "/".join(poke["types"])
        extra = " | lendário ✨" if poke["legendary"] else " | mítico ✨" if poke["mythical"] else ""
        height = f"{poke['height']:.1f}".replace(".", ",")
        weight = f"{poke['weight']:.1f}".replace(".", ",")
        return await ctx.reply(
            f"#{poke['id']:04d} {poke['name']}: tipo {types} | {height} m, {weight} kg | "
            f"{poke['generation']}ª geração{extra} | {poke['image']}"
        )

    @helper("informe que você está se ausentando do chat")
    @usage("para usar: %afk <mensagem>")
    @examples(
        ("%afk fui jantar", "avisa no chat que você saiu, com o motivo"),
        ("%brb", "o mesmo, sem motivo (também: %food, %gn, %shower, %study, %work...)"),
        ("%rafk", "voltou sem querer? retoma o AFK em até 2 minutos"),
    )
    @cooldown(rate=1, per=30, bucket=Bucket.member)
    @command(aliases=[afk["alias"] for afk in AFKs if afk["alias"] != "afk"])
    async def afk(self, ctx: Context, *, content: str = "") -> None:
        if len(content) >= 450:
            return await ctx.reply("essa mensagem é muito comprida")
        invoke_by = ctx.message.content.partition(" ")[0][len(ctx.prefix):].lower()
        afk = [afk for afk in AFKs if afk["alias"] == invoke_by][0]
        alias = afk["alias"]
        action = afk["afk"]
        message = content or afk["emoji"]
        ctx.user.update_status(online=False, alias=alias, message=message)
        return await ctx.reply(f"você {action}: {message}")

    @helper("saiba o valor da conversão de uma moeda em reais")
    @usage("para usar: %currency <sigla_da_moeda> <quantidade>, ex: %currency eur 50 ou %crypto btc 1")
    @examples(
        ("%currency eur 50", "quanto valem 50 euros em reais"),
        ("%crypto btc 1", "o mesmo para criptomoedas"),
        ("%dolar 20", "atalho para o dólar (também: %euro, %libra, %bitcoin)"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["crypto"])
    async def currency(self, ctx: Context, base: str, amount: int = 1) -> None:
        try:
            conversion = await self.currency_api.rate(base=base, quote="BRL")
        except ValueError:
            return await ctx.reply(f"não encontrei a moeda {base.upper()}")
        total = amount * conversion
        return await ctx.reply(f"{base.upper()} {amount:.2f} = BRL {total:.2f}")

    @helper("saiba o valor da conversão de uma moeda em reais")
    @usage("para usar: %dolar <quantidade>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["dollar", "euro", "libra", "bitcoin", "ethereum"])
    async def dolar(self, ctx: Context, amount: int = 1) -> None:
        invoke_by = ctx.message.content.partition(" ")[0][len(ctx.prefix):].lower()
        aliases = {"dolar": "USD", "dollar": "USD", "euro": "EUR", "libra": "GBP", "bitcoin": "BTC", "ethereum": "ETH"}
        base = aliases[invoke_by]
        conversion = await self.currency_api.rate(base=base, quote="BRL")
        total = amount * conversion
        return await ctx.reply(f"{base.upper()} {amount:.2f} = BRL {total:.2f}")

    @helper("calculadora: faça contas, porcentagens, potências, raízes e conversões de unidades")
    @usage("para usar: %math <conta>, ex: %math 2+2*3, %math 15% de 200, %math 2^10, %math raiz(144) ou %math 10 km para mi")
    @examples(
        ("%math 12,50 x 3", "multiplicação (pode usar x ou * e vírgula nos decimais)"),
        ("%math (2+3)*4", "parênteses resolvem primeiro: dá 20"),
        ("%math 1500 / 12", "divisão"),
        ("%math 15% de 200", "porcentagem de um valor: dá 30"),
        ("%math 100 + 10%", "valor com acréscimo: dá 110"),
        ("%math 2^10", "potência (2 elevado a 10)"),
        ("%math raiz(144)", "raiz quadrada"),
        ("%math 10 km para mi", "converte unidades: km, mi, m, ft, kg, lb, celsius, fahrenheit, hours, minutes..."),
        ("%math 100 fahrenheit para celsius", "converte temperatura"),
        ("%math 2 horas para minutos", "converte tempo: horas, minutos e segundos, em qualquer direção"),
        ("%math 5400 segundos para horas", "dá 1,5 horas e o tempo por extenso (1h30min)"),
        ("%math 1h30 para minutos", "também entende 1h30min, 2 horas e 15 minutos e 1:30:00"),
        ("%math 100 horas para dias", "dias também: dá 4,1667 dias (4d04h)"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["evaluate", "calc", "calcular", "conta"])
    async def math(self, ctx: Context, *, content: str = "") -> None:
        if not content.strip():
            return await ctx.reply(ctx.command.usage)
        time_answer = convert_time(content)
        if time_answer:
            return await ctx.reply(time_answer)
        try:
            result = await self.math_api.evaluate(expression=math_expression(content))
            return await ctx.reply(math_result(result))
        except Exception:
            return await ctx.reply(
                f"não consegui calcular isso... veja exemplos com {ctx.prefix}help math "
                f"(ex: {ctx.prefix}math 2+2*3, {ctx.prefix}math 15% de 200, {ctx.prefix}math 10 km para mi)"
            )

    @helper("digite o comando em até 2 minutos após ter retornado do seu AFK para retomá-lo")
    @cooldown(rate=3, per=60)
    @command(aliases=["r" + afk["alias"] for afk in AFKs if afk["alias"] != "afk"])
    async def rafk(self, ctx: Context) -> None:
        if ctx.user.status and not ctx.user.status.online:
            return await ctx.reply("você ainda está ausente")
        returned = self.returned_afk.pop(ctx.user.id, None)
        if not returned or datetime.utcnow() - returned["returned_on"] > RAFK_WINDOW:
            return await ctx.reply("você não voltou de nenhum AFK nos últimos 2 minutos")
        ctx.user.update_status(online=False, alias=returned["alias"], message=returned["message"])
        # mantém o horário de quando saiu, para o "há X" continuar contando de onde parou
        ctx.user.status.updated_on = returned["since"]
        ctx.user.save()
        afk = [afk for afk in AFKs if afk["alias"] == returned["alias"]][0]
        return await ctx.reply(f"você voltou a ficar {afk['rafk']}: {returned['message']}")

    @helper("deixe um lembrete para algum usuário")
    @usage("para usar: %remind <nome_do_usuario|me> <mensagem> (avisa quando a pessoa falar no chat), %remind me in 10min <mensagem> (daqui a um tempo) ou %remind me on 25/12 às 10h <mensagem> (num dia e hora)")
    @examples(
        ("%remind fulano devolve meu cookie", "avisa o fulano na próxima vez que ele falar no chat"),
        ("%remind me in 30min beber água", "te lembra daqui a 30 minutos (também: 2h, 1h30min)"),
        ("%remind me on amanhã às 9h tirar o lixo", "te lembra num dia e hora"),
        ("%remind fulano on 25/12 às 10h feliz natal", "lembra outra pessoa numa data"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["remindme", "lembrete", "lembrar"])
    async def remind(self, ctx: Context, name: str = "", *, content: str = "") -> None:
        invoke_by = ctx.message.content.partition(" ")[0][len(ctx.prefix):].lower()
        if invoke_by == "remindme":
            content = f"{name} {content}"
            name = ctx.author.name
        elif name == "me":
            name = ctx.author.name
        else:
            name = name.lstrip("@").rstrip(",").lower()

        if len(content) > 425:
            return await ctx.reply("essa mensagem é muito comprida")
        elif name == self.bot.nick:
            return await ctx.reply("estou sempre aqui... não precisa me deixar lembretes")
        elif name == ctx.author.name:
            user = ctx.user
        else:
            user = await self.bot.fetch_user_db(name)
            if not user:
                return await ctx.reply(f"@{name} ainda não foi registrado (não usou nenhum comando)")
        if user.settings and not user.settings.mention:
            return await ctx.reply("esse usuário optou por não permitir ser mencionado")

        mention = "você" if name == ctx.author.name else f"@{name}"

        if content.startswith("in "):
            text, seconds = parse_duration(content[3:])
            if not text and config.witai_duration_key:
                text, seconds = await self.witai_api.get_duration(message=content)
            if not text or not seconds:
                return await ctx.reply(f"não entendi para daqui quanto tempo eu devo te lembrar (ex: {ctx.prefix}remind me in 2min teste)")
            date = datetime.utcnow() + timedelta(seconds=seconds)
            if date <= datetime.utcnow() + timedelta(seconds=60):
                return await ctx.reply("o tempo mínimo para lembretes cronometrados é 1 minuto")
            # removeprefix, não lstrip: lstrip("in ") tira letras soltas ("in nada" virava "ada")
            content = content.removeprefix("in ").replace(text, "", 1).strip()
            delta = timeago(date, reverse=True).humanize(precision=3)
            ScheduledReminder.add(to_user_id=user.id, from_user_id=ctx.author.id, message=content, remind_at=date)
            return await ctx.reply(f"{mention} será lembrado disso daqui {delta} ⏲️")

        if content.startswith(("on ", "at ")):
            tz = ZoneInfo(config.timezone)
            text, local_date = parse_datetime(content[3:], now=datetime.now(tz))
            if not text and config.witai_datetime_key:
                text, date_string = await self.witai_api.get_datetime(message=content)
                try:
                    local_date = datetime.fromisoformat(date_string)
                except (TypeError, ValueError):
                    local_date = None
            if not text or not local_date:
                return await ctx.reply(f"não entendi quando eu devo te lembrar (ex: {ctx.prefix}remind me on 25/12 às 10h teste)")
            # o Wit.ai devolve a data no fuso do app (ex.: -03:00); o banco guarda em UTC
            if local_date.tzinfo:
                date = local_date.astimezone(timezone.utc).replace(tzinfo=None)
            else:
                date = local_date
            if date <= datetime.utcnow() + timedelta(seconds=60):
                return await ctx.reply("o tempo mínimo para lembretes agendados é 1 minuto")
            content = content[3:].replace(text, "", 1).strip()
            ScheduledReminder.add(to_user_id=user.id, from_user_id=ctx.author.id, message=content, remind_at=date)
            when = local_date.strftime("%d/%m/%Y, às %H:%M:%S")
            return await ctx.reply(f"{mention} será lembrado disso em {when} 📅")

        if user.reminders and len(user.reminders) > 15:
            return await ctx.reply(f"já existem muitos lembretes pendentes para {mention}")
        user.add_reminder(user_id=ctx.author.id, message=content)
        return await ctx.reply(f"{mention} será lembrado disso na próxima vez que falar no chat 📝")

    @helper("procure um emote do 7TV: primeiro nos emotes do canal, depois nos globais e por fim no site todo")
    @usage("para usar: %emote <nome_do_emote>")
    @examples(
        ("%emote catJAM", "procura o emote no canal, depois nos globais e depois no 7TV todo"),
        ("%emote", "sem nada: um emote aleatório do canal"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["7tv", "emotes"])
    async def emote(self, ctx: Context, name: str = "") -> None:
        name = name.strip()
        try:
            channel = await self.seventv_api.channel_emotes(str(ctx.channel.id))
            if not name:
                if not channel:
                    return await ctx.reply("este canal não usa emotes do 7TV. Para procurar um: %emote <nome>")
                emote = random.choice(channel)
                return await ctx.reply(f"este canal tem {len(channel)} emotes do 7TV, um deles: {emote['name']} {emote_url(emote)}")
            if emote := pick(channel, name):
                return await ctx.reply(f"{emote['name']}{self.emote_details(emote)} está neste canal: {emote_url(emote)}")
            if emote := pick(await self.seventv_api.global_emotes(), name):
                return await ctx.reply(f"{emote['name']} é um emote global do 7TV: {emote_url(emote)}")
            found = await self.seventv_api.search(name)
        except Exception:
            return await ctx.reply("não consegui falar com o 7TV agora, tente de novo daqui a pouco")
        emote = pick(found, name) or (found[0] if found else None)
        if not emote:
            return await ctx.reply("não achei nenhum emote do 7TV com esse nome")
        return await ctx.reply(
            f"{emote['name']}{self.emote_details(emote)} não está neste canal, mas existe no 7TV: {emote_url(emote)}"
        )

    @staticmethod
    def emote_details(emote: dict) -> str:
        details = [f"de {emote['owner']}"] if emote["owner"] else []
        if emote["animated"]:
            details.append("animado")
        return f" ({', '.join(details)})" if details else ""

    @helper("traduza uma mensagem: sem dizer o idioma, vai para o português; diga os idiomas pelo nome ou pela sigla")
    @usage("para usar: %t <mensagem> (para o português), %t inglês->espanhol <mensagem>, %t ->inglês <mensagem> ou %t para japonês <mensagem>. Lista de idiomas: %t idiomas")
    @examples(
        ("%t how are you?", "de qualquer idioma para o português"),
        ("%t ->inglês bom dia", "do português (ou de qualquer idioma) para o inglês"),
        ("%t para espanhol eu te amo", "o mesmo, escrito por extenso"),
        ("%t inglês->japonês good night", "de um idioma para outro, pelo nome"),
        ("%t en->ko thank you", "o mesmo, pelas siglas (en é inglês, ko é coreano)"),
        ("%t idiomas", "mostra os idiomas e as siglas que o bot entende"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["t", "traduzir", "tradutor"])
    async def translate(self, ctx: Context, *, content: str = "") -> None:
        content = content.strip()
        if not content:
            return await ctx.reply(ctx.command.usage)
        if plain(content) in ("idiomas", "idioma", "linguas", "siglas", "lista"):
            return await ctx.reply(f"idiomas do {ctx.prefix}t: {languages_list()}")
        source, target = "auto", "pt"
        first, _, rest = content.partition(" ")
        match = re.fullmatch(r"([^\s>]*)->([^\s>]*)", first)  # origem->destino, origem-> ou ->destino
        if match:
            names, content = match.groups(), rest.strip()
            codes = [language_code(name) if name else None for name in names]
            unknown = [name for name, code in zip(names, codes) if name and not code]
            if unknown:
                return await ctx.reply(f"não conheço o idioma \"{unknown[0]}\". Veja a lista com {ctx.prefix}t idiomas")
            source, target = codes[0] or "auto", codes[1] or "pt"
        else:
            # "%t para inglês bom dia" (só quando a palavra depois do "para" é um idioma)
            words = content.split(" ", 2)
            if len(words) >= 3 and plain(words[0]) in ("para", "pra", "em") and language_code(words[1]) not in (None, "auto"):
                target, content = language_code(words[1]), words[2]
        if not content:
            return await ctx.reply(f"faltou a mensagem, ex: {ctx.prefix}t ->inglês bom dia")
        translation = await self.translator_api.translate(text=content, source=source, target=target)
        if not translation or translation == content:
            return await ctx.reply("não foi possível traduzir isso")
        return await ctx.reply(translation)

    @helper("veja a previsão do tempo dos próximos dias de uma cidade do Brasil (CPTEC/INPE)")
    @usage("para usar: %previsao <cidade> (ou <cidade>, <UF>), ex: %previsao curitiba, %previsao santa maria, rs")
    @examples(
        ("%previsao recife", "os próximos 4 dias, com mínima e máxima"),
        ("%previsao bom jesus, pi", "diga o estado quando houver cidades com o mesmo nome"),
        ("%previsao", "sem nada: usa a cidade salva com %savecity"),
        ("%wt recife", "para o clima de agora, use o %wt"),
    )
    @cooldown(rate=2, per=15, bucket=Bucket.member)
    @command(aliases=["previsão", "previsaodotempo", "previsãodotempo", "forecast", "semana"])
    async def previsao(self, ctx: Context, *, content: str = "") -> None:
        content = content.strip() or (ctx.user.settings.city if ctx.user and ctx.user.settings else "") or ""
        if not content:
            return await ctx.reply(f"para usar: {ctx.prefix}previsao <cidade> (ou salve sua cidade com {ctx.prefix}savecity)")
        name, _, state = content.partition(",")
        name, state = name.strip(), state.strip().upper()
        try:
            cities = await self.brasil_api.cptec_cities(name.lower())
            wanted = plain(name)
            matches = [c for c in cities if not state or c.get("estado") == state]
            city = next((c for c in matches if plain(c["nome"]) == wanted), matches[0] if matches else None)
            if not city:
                return await ctx.reply("não achei essa cidade no Brasil (a previsão do CPTEC é só de cidades brasileiras)")
            days = await self.brasil_api.forecast(city["id"], days=4)
        except Exception:
            return await ctx.reply("não consegui falar com o CPTEC agora, tente de novo daqui a pouco")
        if not days:
            return await ctx.reply("o CPTEC ainda não tem a previsão dessa cidade")
        today = datetime.now(ZoneInfo(config.timezone)).date()
        parts = []
        for day in days:
            when = date.fromisoformat(day["data"])
            label = "hoje" if when == today else "amanhã" if when == today + timedelta(days=1) else WEEKDAYS[when.weekday()]
            parts.append(f"{label} {forecast_emoji(day.get('condicao_desc', ''))} {day['min']}° a {day['max']}°")
        others = [c for c in cities if plain(c["nome"]) == plain(city["nome"]) and c is not city]
        hint = f" (é outra? use {ctx.prefix}previsao {name}, UF)" if others and not state else ""
        return await ctx.reply(f"{city['nome']} ({city['estado']}): " + " | ".join(parts) + hint)

    @helper("saiba o clima atual de alguma cidade")
    @usage("para usar: %wt <cidade> (ou <cidade>, <UF> ou <cidade>, <país>, ex: %wt barbacena, mg ou %wt toledo, es)")
    @examples(
        ("%wt curitiba", "o clima agora numa cidade"),
        ("%wt barbacena, mg", "diga o estado quando houver cidades com o mesmo nome"),
        ("%wt toledo, es", "cidade de outro país: nome, sigla do país"),
        ("%savecity curitiba", "salva a sua cidade; depois é só digitar %wt"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["wt", "clima", "tempo"])
    async def weather(self, ctx: Context, *, content: str = "") -> None:
        content = content.strip() or (ctx.user.settings.city if ctx.user and ctx.user.settings else "") or ""
        if not content:
            return await ctx.reply(f"para usar: {ctx.prefix}wt <cidade> (ou salve sua cidade com {ctx.prefix}setcity)")
        try:
            if config.weather_key:
                # o OpenWeather sem país procura no mundo todo e costuma errar cidades brasileiras
                weather = await self.weather_api.prediction(location=content if "," in content else f"{content}, br")
            else:
                # o Open-Meteo procura no mundo todo, preferindo cidades do Brasil (ver open_meteo.py)
                weather = await self.open_meteo_api.prediction(location=content)
            city = weather["name"]
            country = weather["country"]
            status = weather["description"]
            temperature = weather["temp"]
            feels_like = weather["temp_feels_like"]
            wind = weather["speed"]
            humidiy = weather["humidity"]
            emoji = weather["emoji"]
            return await ctx.reply(
                f"em {city} ({country}): {status} {emoji}, {temperature}°C (sensação de "
                f"{feels_like}°C), ventos a {wind}m/s e {humidiy}% de umidade"
            )
        except Exception:
            return await ctx.reply(f"não achei o clima desse lugar (tente {ctx.prefix}wt cidade, UF ou {ctx.prefix}wt cidade, país)")

    @routine(delta=timedelta(seconds=30), wait_first=True)
    async def routine_remind(self) -> None:
        now = datetime.utcnow()
        for remind in ScheduledReminder.all():  # ordenados por remind_at
            if remind.remind_at > now:
                break  # o resto também é futuro
            user_to = await self.bot.fetch_user_db(id=remind.to_user_id)
            if not user_to or (user_to.settings and not user_to.settings.mention):
                remind.delete()
                continue
            channel = self.bot.channels.get(user_to.last_channel)
            can_send = bool(channel and channel.online and user_to.last_channel in self.bot.joined)
            if not can_send:
                # Antes ficava na fila para sempre (canal fora) ou era reavaliado a cada 30s.
                # Depois do limite, vira um lembrete comum: entregue quando a pessoa falar.
                if now - remind.remind_at >= SCHEDULED_LATE_LIMIT:
                    self.to_chat_reminder(user_to, remind)
                continue
            if now - remind.remind_at >= SCHEDULED_LATE_LIMIT:
                # atrasou demais (ex.: bot estava fora do ar): também vira lembrete comum
                self.to_chat_reminder(user_to, remind)
                continue
            user_from = await self.bot.fetch_user_db(id=remind.from_user_id)
            mention = "você" if not user_from or user_to.id == user_from.id else f"@{user_from.name}"
            delta = timeago(remind.created_on).humanize(precision=3, short=True)
            await self.bot.send_to(user_to.last_channel, f"@{user_to.name}, {mention} deixou um lembrete: {remind.message} (há {delta})")
            remind.delete()

    @staticmethod
    def to_chat_reminder(user_to, remind: ScheduledReminder) -> None:
        """Troca o lembrete agendado por um comum (entregue quando a pessoa falar no chat)."""
        user_to.add_reminder(user_id=remind.from_user_id, message=remind.message, created_on=remind.created_on)
        remind.delete()


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Tools(bot))
