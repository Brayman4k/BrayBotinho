# -*- coding: utf-8 -*-
import unicodedata
from zoneinfo import ZoneInfo
from braybotinho import config
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Bucket, Cog, Context, cooldown, command, helper, usage
from braybotinho.services.brasilapi import BrasilAPI
from braybotinho.services.dicionario_aberto import DicionarioAberto
from braybotinho.services.wikipedia import Wikipedia
from braybotinho.utils.moon import moon
from braybotinho.utils.time import datetime
from braybotinho.services.translator import Translator
from braybotinho.services.uselessfacts import UselessFacts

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


class Curiosidades(Cog):
    """Curiosidades

    Fatos, Wikipédia, dicionário, o que aconteceu hoje, DDD e a fase da lua
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot
        self.wikipedia_api = Wikipedia(contact=config.bot_contact)
        self.dictionary_api = DicionarioAberto()
        self.brasil_api = BrasilAPI()
        self.facts_api = UselessFacts()
        self.translator_api = Translator()

    async def component_teardown(self) -> None:
        await self.wikipedia_api.close()
        await self.dictionary_api.close()
        await self.brasil_api.close()
        await self.facts_api.close()
        await self.translator_api.close()

    @staticmethod
    def today():
        return datetime.now(ZoneInfo(config.timezone)).date()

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

    @helper("receba uma curiosidade aleatória (vem em inglês e o bot traduz)")
    @cooldown(rate=2, per=10, bucket=Bucket.member)
    @command(aliases=["curiosidades", "fato", "fatos", "sabiaque", "vocesabia"])
    async def curiosidade(self, ctx: Context) -> None:
        try:
            fact = await self.facts_api.random()
        except Exception:
            return await ctx.reply("não consegui buscar uma curiosidade agora, tente de novo daqui a pouco")
        try:
            translated = await self.translator_api.translate(text=fact, source="en", target="pt")
        except Exception:
            translated = None
        if translated:
            return await ctx.reply(f"🤓 você sabia? {translated}")
        return await ctx.reply(f"🤓 (não consegui traduzir agora) {fact}")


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
    await bot.add_component(Curiosidades(bot))
