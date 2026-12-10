# -*- coding: utf-8 -*-
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from braybotinho import config
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Bucket, Cog, Context, cooldown, command, examples, helper, usage
from braybotinho.services.loterias import GAMES, Loterias
from braybotinho.services.memegen import POPULAR, Memegen
from braybotinho.services.open_meteo import OpenMeteo
from braybotinho.services.paises import Paises, flag

MEMES_LIST = "https://github.com/Brayman4k/braybotinho/blob/main/MEMES.md"
WEEKDAYS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def money(value: float) -> str:
    """7000000 -> "R$ 7 milhões"; 450000 -> "R$ 450 mil"; 804.73 -> "R$ 804,73"."""
    if value >= 1_000_000:
        number = f"{value / 1_000_000:.1f}".replace(".", ",").removesuffix(",0")
        return f"R$ {number} {'milhão' if number == '1' else 'milhões'}"
    if value >= 10_000:
        return f"R$ {value / 1000:.0f} mil"
    return "R$ " + f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def thousands(value: float) -> str:
    return f"{value:,.0f}".replace(",", ".")


def people(value: int) -> str:
    if value >= 1_000_000_000:
        return f"{value / 1_000_000_000:.2f}".replace(".", ",") + " bilhões"
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}".replace(".", ",").removesuffix(",0") + " milhões"
    return thousands(value)


class World(Cog):
    """Mundo

    Loterias, países, a hora pelo mundo e memes
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot
        self.loterias_api = Loterias()
        self.paises_api = Paises()
        self.open_meteo_api = OpenMeteo()
        self.memegen_api = Memegen()

    async def component_teardown(self) -> None:
        await self.loterias_api.close()
        await self.paises_api.close()
        await self.open_meteo_api.close()
        await self.memegen_api.close()

    @helper("veja o último resultado de uma loteria da Caixa")
    @usage("para usar: %loteria <megasena|lotofacil|quina|lotomania|duplasena|timemania|diadesorte|milionaria>")
    @examples(
        ("%loteria megasena", "o último resultado da Mega-Sena"),
        ("%quina", "atalho direto para uma loteria"),
    )
    @cooldown(rate=2, per=15, bucket=Bucket.channel)
    @command(aliases=["loterias", "megasena", "mega", "lotofacil", "lotofácil", "quina", "milionaria"])
    async def loteria(self, ctx: Context, *, game: str = "") -> None:
        invoked = (getattr(ctx, "invoked_with", "") or "").lower().replace("lotofácil", "lotofacil")
        key = (game.strip().lower().replace(" ", "").replace("-", "") or invoked or "megasena")
        if key in ("loteria", "loterias"):
            key = "megasena"
        if key not in GAMES:
            return await ctx.reply(
                f"para usar: {ctx.prefix}loteria <megasena, lotofacil, quina, lotomania, duplasena, timemania, diadesorte ou milionaria>"
            )
        code, title = GAMES[key]
        data = await self.loterias_api.latest(code)
        numbers = " ".join(data.get("listaDezenas") or [])
        parts = [f"🍀 {title} {data['numero']} ({data['dataApuracao'][:5]}): {numbers}"]
        if data.get("listaDezenasSegundoSorteio"):
            parts[0] += f" / 2º sorteio: {' '.join(data['listaDezenasSegundoSorteio'])}"
        if data.get("trevosSorteados"):
            parts[0] += f" + trevos {' '.join(data['trevosSorteados'])}"
        extra = (data.get("nomeTimeCoracaoMesSorte") or "").strip("\x00 ").strip()
        if extra:
            label = "mês da sorte" if code == "diadesorte" else "time do coração"
            if "/" in extra:  # "MANAUS           /AM" -> "Manaus/AM"
                team, state = (part.strip() for part in extra.split("/", 1))
                extra = f"{team.title()}/{state.upper()}"
            else:
                extra = extra.title()
            parts[0] += f" + {label}: {extra}"
        top = (data.get("listaRateioPremio") or [{}])[0]
        if data.get("acumulado") or not top.get("numeroDeGanhadores"):
            parts.append("acumulou! 💸")
        else:
            winners = top["numeroDeGanhadores"]
            parts.append(f"{winners} {'ganhador' if winners == 1 else 'ganhadores'} de {money(top['valorPremio'])}")
        if data.get("dataProximoConcurso") and data.get("valorEstimadoProximoConcurso"):
            parts.append(f"próximo sorteio {data['dataProximoConcurso'][:5]}, estimativa de {money(data['valorEstimadoProximoConcurso'])}")
        return await ctx.reply(" | ".join(parts))

    @helper("veja capital, continente, língua, moeda, área e população de um país")
    @usage("para usar: %pais <nome do país>")
    @cooldown(rate=2, per=10, bucket=Bucket.member)
    @command(aliases=["país", "paises", "países", "country"])
    async def pais(self, ctx: Context, *, name: str = "") -> None:
        if not name.strip():
            return await ctx.reply(f"para usar: {ctx.prefix}pais <nome do país>")
        code = await self.paises_api.find_code(name)
        if not code:
            return await ctx.reply("não achei esse país")
        country = await self.paises_api.country(code)
        if not country:
            return await ctx.reply("não achei esse país")
        location = country.get("localizacao") or {}
        region = ((location.get("sub-regiao") or {}).get("nome") or (location.get("regiao") or {}).get("nome") or "")
        region = region.split(" (")[0].strip()
        capital = ((country.get("governo") or {}).get("capital") or {}).get("nome")
        languages = ", ".join(language["nome"] for language in country.get("linguas") or [] if language.get("nome"))
        currencies = ", ".join(currency["nome"] for currency in country.get("unidades-monetarias") or [] if currency.get("nome"))
        head = f"{flag(code)} {country['nome']['abreviado']}"
        if capital:
            head += f": capital {capital}"
        parts = [head + (f", {region}" if region else "")]
        if languages:
            parts.append(f"{'línguas' if ',' in languages else 'língua'}: {languages}")
        if currencies:
            parts.append(f"moeda: {currencies}")
        area = (country.get("area") or {}).get("total")
        if area:
            parts.append(f"{thousands(float(str(area).replace(',', '.')))} km²")
        population = await self.paises_api.population(code)
        if population:
            parts.append(f"{people(population[1])} de habitantes ({population[0]})")
        return await ctx.reply(" | ".join(parts))

    @helper("veja que horas são agora em qualquer cidade do mundo")
    @usage("para usar: %hora <cidade> (sem nada: a sua cidade salva com %savecity, ou Brasília)")
    @examples(
        ("%hora tokyo", "que horas são em Tóquio"),
        ("%hora lisboa", "funciona com qualquer cidade do mundo"),
        ("%hora", "sem nada: a hora da sua cidade salva com %savecity (ou de Brasília)"),
    )
    @cooldown(rate=2, per=10, bucket=Bucket.member)
    @command(aliases=["horas", "fuso", "horario", "horário"])
    async def hora(self, ctx: Context, *, city: str = "") -> None:
        home = ZoneInfo(config.timezone)
        saved = not city.strip()
        if saved:
            city = (ctx.user.settings.city if ctx.user and ctx.user.settings else "") or ""
        if not city.strip():
            now = datetime.now(home)
            return await ctx.reply(f"🕐 em Brasília agora são {now:%H:%M} de {WEEKDAYS[now.weekday()]}")
        try:
            # a cidade salva pode vir como "toledo, es" (formato do %wt): o nome é o que vem antes da vírgula
            place = await self.open_meteo_api.place(city.split(",")[0].strip() if saved else city)
        except LookupError:
            place = None
        if not place or not place.get("timezone"):
            if saved:  # não achou a cidade salva: mostra Brasília, como antes
                now = datetime.now(home)
                return await ctx.reply(f"🕐 em Brasília agora são {now:%H:%M} de {WEEKDAYS[now.weekday()]}")
            return await ctx.reply("não achei essa cidade" if not place else "não sei o fuso horário dessa cidade")
        now = datetime.now(ZoneInfo(place["timezone"]))
        here = datetime.now(home)
        diff = (now.utcoffset() - here.utcoffset()).total_seconds() / 3600
        if diff == 0:
            relative = "mesmo horário de Brasília"
        else:
            whole, minutes = int(abs(diff)), round(abs(diff) % 1 * 60)
            hours = f"{whole}h{minutes:02d}" if minutes else f"{whole}h"
            relative = f"{hours} {'a mais' if diff > 0 else 'a menos'} que Brasília"
        where = place["name"] + (f" ({place['country']})" if place.get("country") and place["country"] != place["name"] else "")
        day = "" if now.date() == here.date() else " (amanhã)" if now.date() > here.date() else " (ontem)"
        return await ctx.reply(f"🕐 em {where} agora são {now:%H:%M} de {WEEKDAYS[now.weekday()]}{day}, {relative}")

    @helper("crie um meme com um modelo e o seu texto")
    @usage("para usar: %meme <modelo> <texto de cima> / <texto de baixo>, ex: %meme drake estudar / jogar")
    @examples(
        ("%meme drake estudar / jogar", "o texto antes da barra vai em cima, o depois vai embaixo"),
        ("%meme stonks investi em cookies", "modelo com uma linha só"),
        ("%meme", "mostra os modelos mais usados e o link da lista completa"),
    )
    @cooldown(rate=2, per=15, bucket=Bucket.member)
    @command(aliases=["memes", "memegen"])
    async def meme(self, ctx: Context, name: str = "", *, text: str = "") -> None:
        models = ", ".join(POPULAR)
        if not name:
            return await ctx.reply(
                f"para usar: {ctx.prefix}meme <modelo> <texto de cima> / <texto de baixo>. "
                f"Alguns modelos: {models}. Lista completa: {MEMES_LIST}"
            )
        template = await self.memegen_api.template(name)
        if not template:
            return await ctx.reply(f"não conheço o modelo \"{name}\". Lista completa: {MEMES_LIST}")
        template_id, line_count = template
        # "/" ou "|" separam as linhas do meme
        lines = [line.strip() for line in re.split(r"[|/]", text)] if text.strip() else []
        if not any(lines):
            return await ctx.reply(f"faltou o texto: {ctx.prefix}meme {name} <texto de cima> / <texto de baixo>")
        if len(lines) > max(line_count, 1):  # junta o que sobrar na última linha
            lines = lines[: line_count - 1] + [" ".join(lines[line_count - 1:])]
        return await ctx.reply(f"🖼️ {self.memegen_api.url(template_id, lines)}")


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(World(bot))
