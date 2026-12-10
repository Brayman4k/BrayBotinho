# -*- coding: utf-8 -*-
import random
import re

from braybotinho import config
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Bucket, Cog, Context, cooldown, command, helper, routine, usage
from braybotinho.models.reminder import ScheduledReminder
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
from braybotinho.utils.when import parse_datetime, parse_duration
from datetime import timezone
from zoneinfo import ZoneInfo

from braybotinho.utils.time import datetime, timeago, timedelta

AFKs = json_to_dict("braybotinho//data//afk.json")
# lembretes agendados que atrasaram mais que isso (bot fora do ar, canal desligado...) viram
# lembretes comuns, entregues na próxima vez que a pessoa falar no chat
SCHEDULED_LATE_LIMIT = timedelta(hours=1)
RAFK_WINDOW = timedelta(minutes=2)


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
    @usage("para usar: %topnomes <década> <homens|mulheres>")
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
    @usage("para usar: %currency <sigla_da_moeda> <quantidade>")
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

    @helper("saiba o resultado de alguma expressão matemática")
    @usage("para usar: %math <expressao_matematica>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["evaluate", "calc"])
    async def math(self, ctx: Context, *, content: str) -> None:
        try:
            result = await self.math_api.evaluate(expression=content)
            return await ctx.reply(result.replace("Infinity", "infinito").replace("NaN", "🤯"))
        except Exception:
            return await ctx.reply(
                "não consegui calcular isso... lembre-se: use * para multiplicação, "
                "use / para divisão, e use ponto em vez de vírgula para números decimais"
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
    @usage("para usar: %remind <nome_do_usuario> <mensagem>")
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

    @helper("saiba a tradução de alguma mensagem")
    @usage("para usar: %t <mensagem>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["t", "traduzir", "tradutor"])
    async def translate(self, ctx: Context, options: str, *, content: str = "") -> None:
        match = re.match(r"(\w{2})?->(\w{2})?", options)  # source->target or source-> or ->target
        if match:
            source, target = match.groups()
        else:
            content = f"{options} {content}"
            source = target = None
        source = source if source else "auto"
        target = target if target else "pt"
        translation = await self.translator_api.translate(text=content.strip(), source=source, target=target)
        if not translation or translation == content:
            return await ctx.reply("não foi possível traduzir isso")
        return await ctx.reply(translation)

    @helper("saiba o clima atual de alguma cidade")
    @usage("para usar: %wt <cidade> (ou <cidade>, <país>, ex: %wt toledo, es)")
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
            return await ctx.reply("não há nenhuma previsão para esse local")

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
