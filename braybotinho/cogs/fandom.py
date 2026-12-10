# -*- coding: utf-8 -*-
import asyncio
import random
from collections import Counter

from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Bucket, Cog, Context, Username, cooldown, command, helper, normalize_name, usage
from braybotinho.ext.database import db, to_db_datetime
from braybotinho.models.user import UserModel
from braybotinho.cogs.interact import ranking_link
from braybotinho.services.hpapi import HOUSES, HPAPI, describe_character, simplify
from braybotinho.services.swapi import SWAPI
from braybotinho.utils.convert import str_to_int
from braybotinho.utils.rand import random_line_from_txt
from braybotinho.utils.time import datetime

G, S, R, H = "Gryffindor", "Slytherin", "Ravenclaw", "Hufflepuff"
# perguntas do %chapeu: (pergunta, {casa: resposta}); 4 são sorteadas e as respostas embaralhadas
SORTING_QUESTIONS = [
    ("O que você mais valoriza?", {G: "coragem", S: "ambição", R: "inteligência", H: "lealdade"}),
    ("Num jogo em grupo, você é quem...", {
        G: "vai na frente sem pensar duas vezes", S: "monta a estratégia pra ganhar de qualquer jeito",
        R: "lê todas as regras e acha a brecha", H: "garante que ninguém fique de fora",
    }),
    ("Qual matéria de Hogwarts você escolheria?", {
        G: "Defesa Contra as Artes das Trevas", S: "Poções", R: "Feitiços", H: "Herbologia",
    }),
    ("Que lugar de Hogwarts você queria explorar?", {
        G: "a Floresta Proibida", S: "as masmorras do castelo", R: "a Seção Reservada da biblioteca",
        H: "as cozinhas, com os elfos",
    }),
    ("Como você quer ser lembrado(a)?", {
        G: "como herói", S: "como alguém poderoso", R: "como um gênio", H: "como um amigo de verdade",
    }),
    ("O streamer perdeu feio na live. Você...", {
        G: "manda ele tentar de novo agora", S: "já pensa em como ganhar dele", R: "explica no chat onde ele errou",
        H: "manda um gg e um cookie",
    }),
    ("Que poção você tomaria?", {
        G: "uma que te deixa invencível num duelo", S: "Felix Felicis, a sorte líquida",
        R: "uma que te dá todo o conhecimento do mundo", H: "uma que deixa todo mundo ao seu redor feliz",
    }),
    ("Você achou uma varinha perdida. O que faz?", {
        G: "testa uns feitiços nela na hora", S: "guarda, vai que é poderosa", R: "estuda de que madeira e núcleo ela é",
        H: "procura o dono até achar",
    }),
]
REDO_WORDS = ("refazer", "denovo", "de novo", "novamente", "reset")
GLOBAL_WORDS = ("geral", "global", "todos")

# cor do sabre de luz: (peso em 100, cor, emoji, comentário)
SABERS = [
    (30, "azul", "🔵", "Jedi guardião, como o Obi-Wan"),
    (28, "verde", "🟢", "Jedi consular, como o Yoda"),
    (20, "vermelho", "🔴", "cuidado, isso é coisa de Sith"),
    (8, "roxo", "🟣", "raríssimo, como o do Mace Windu"),
    (7, "amarelo", "🟡", "Jedi sentinela, como a Rey no final"),
    (4, "branco", "⚪", "purificado, como o da Ahsoka"),
    (2, "laranja", "🟠", "cor de quem não segue lado nenhum"),
    (1, "preto", "⚫", "é o Sabre Negro dos mandalorianos 😳"),
]


def saber_color(name: str) -> tuple[str, str, str]:
    roll = str_to_int(f"sabre:{name}") % 100
    for weight, color, emoji, comment in SABERS:
        if roll < weight:
            return color, emoji, comment
        roll -= weight
    return SABERS[0][1:]


def house_of(user_id) -> str:
    row = db.fetchone("SELECT house FROM hogwarts_houses WHERE user_id = ?", (str(user_id),))
    return row["house"] if row else ""


def save_house(user_id, house: str, channel: str) -> None:
    db.execute(
        "INSERT INTO hogwarts_houses (user_id, house, channel, created_on) VALUES (?, ?, ?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET house = excluded.house, channel = excluded.channel, created_on = excluded.created_on",
        (str(user_id), house, channel, to_db_datetime(datetime.utcnow())),
    )


def count_houses(channel: str = "") -> Counter:
    where, params = ("WHERE channel = ?", (channel,)) if channel else ("", ())
    rows = db.fetchall(f"SELECT house, COUNT(*) AS n FROM hogwarts_houses {where} GROUP BY house", params)
    return Counter({row["house"]: row["n"] for row in rows})


def house_name(house: str) -> str:
    name, emoji = HOUSES[house]
    return f"{name} {emoji}"


class Fandom(Cog):
    """Fandoms

    Harry Potter e Star Wars: personagens, feitiços, o Chapéu Seletor e sabres de luz
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot
        self.hp_api = HPAPI()
        self.sw_api = SWAPI()
        self.sorting: set[str] = set()  # quem está no meio do quiz do %chapeu

    async def component_teardown(self) -> None:
        await self.hp_api.close()
        await self.sw_api.close()

    @helper("veja casa, patrono, varinha e ator de um personagem de Harry Potter")
    @usage("para usar: %hp <personagem>")
    @cooldown(rate=3, per=15, bucket=Bucket.member)
    @command(aliases=["harrypotter", "potter"])
    async def hp(self, ctx: Context, *, name: str = "") -> None:
        if not name.strip():
            return await ctx.reply(f"para usar: {ctx.prefix}hp <personagem>")
        char = await self.hp_api.find(name)
        if not char:
            return await ctx.reply("não achei esse personagem de Harry Potter")
        return await ctx.reply(describe_character(char))

    @helper("receba um feitiço de Harry Potter e o que ele faz (ou procure um pelo nome)")
    @usage("para usar: %feitico <nome do feitiço>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["feitiço", "feiticos", "feitiços", "spell"])
    async def feitico(self, ctx: Context, *, name: str = "") -> None:
        if name.strip():
            query = simplify(name)
            with open("braybotinho/data/feiticos.txt", encoding="utf-8") as file:
                spells = [line.strip().split("|", 1) for line in file if "|" in line]
            found = next((s for s in spells if simplify(s[0]) == query), None) or next(
                (s for s in spells if query in simplify(s[0])), None
            )
            if not found:
                return await ctx.reply("não conheço esse feitiço")
            spell, description = found
        else:
            spell, description = random_line_from_txt("braybotinho//data//feiticos.txt").split("|", 1)
        return await ctx.reply(f"🪄 {spell}: {description}")

    async def ask(self, ctx: Context, number: int, question: str, answers: dict) -> str:
        """Faz uma pergunta do quiz e devolve a casa da resposta (ou "" se acabar o tempo)."""
        houses = list(answers)
        random.shuffle(houses)
        options = " ".join(f"{i}) {answers[house]}" for i, house in enumerate(houses, start=1))
        await ctx.reply(f"🎩 {number}/4: {question} {options} (responda com o número)")
        check = lambda message: (
            message.author
            and str(message.author.id) == str(ctx.author.id)
            and message.channel.name == ctx.channel.name
            and message.content.strip() in ("1", "2", "3", "4")
        )
        try:
            message = await self.bot.wait_for_message(check, timeout=60)
        except asyncio.TimeoutError:
            return ""
        return houses[int(message.content.strip()) - 1]

    @helper("faça o quiz do Chapéu Seletor e descubra sua casa de Hogwarts")
    @usage("para usar: %chapeu (ou %chapeu refazer, para fazer de novo)")
    @cooldown(rate=1, per=30, bucket=Bucket.member)
    @command(aliases=["chapéu", "chapeuseletor", "chapéuseletor", "sorting"])
    async def chapeu(self, ctx: Context, *, option: str = "") -> None:
        if not ctx.user:
            return None
        user_id = str(ctx.author.id)
        if user_id in self.sorting:
            return await ctx.reply("você já está no meio do quiz, responda com o número")
        current = await asyncio.to_thread(house_of, user_id)
        if current and option.strip().lower() not in REDO_WORDS:
            return await ctx.reply(
                f"o Chapéu já te colocou na {house_name(current)}! use {ctx.prefix}chapeu refazer para fazer o quiz de novo"
            )
        self.sorting.add(user_id)
        try:
            scores = Counter()
            for number, (question, answers) in enumerate(random.sample(SORTING_QUESTIONS, 4), start=1):
                house = await self.ask(ctx, number, question, answers)
                if not house:
                    return await ctx.reply(f"o Chapéu cansou de esperar 😴 use {ctx.prefix}chapeu para tentar de novo")
                scores[house] += 1
            best = max(scores.values())
            tied = sorted(house for house, score in scores.items() if score == best)
            # empate: o Chapéu decide, mas sempre do mesmo jeito para a mesma pessoa
            house = tied[str_to_int(f"chapeu:{ctx.author.name}") % len(tied)]
            await asyncio.to_thread(save_house, user_id, house, ctx.channel.name)
            doubt = " (foi difícil decidir...)" if len(tied) > 1 else ""
            # sem 🎩 aqui: a Twitch mostrou ":tophat:" no lugar do emoji nessa mensagem
            return await ctx.reply(f"o Chapéu diz: hmm{doubt}... {house_name(house).upper()}!")
        finally:
            self.sorting.discard(user_id)

    @helper("veja quantas pessoas do canal (ou de todos os canais) estão em cada casa de Hogwarts")
    @usage("para usar: %casas <geral>")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["hogwarts", "rankcasas"])
    async def casas(self, ctx: Context, *, option: str = "") -> None:
        return await self.house_counts(ctx, option)

    @helper("veja de qual casa de Hogwarts alguém é (sozinho, mostra as casas do canal)")
    @usage("para usar: %casa <nome_do_usuario|eu|geral>")
    @cooldown(rate=3, per=15, bucket=Bucket.member)
    @command(aliases=["casade", "minhacasa"])
    async def casa(self, ctx: Context, *, option: str = "") -> None:
        word = option.strip().split()[0] if option.strip() else ""
        if (getattr(ctx, "invoked_with", "") or "").lower() == "minhacasa" and not word:
            word = "eu"
        if word and word.lower() not in GLOBAL_WORDS:
            return await self.house_of_user(ctx, normalize_name(word))
        return await self.house_counts(ctx, option)

    async def house_counts(self, ctx: Context, option: str) -> None:
        everywhere = option.strip().lower() in GLOBAL_WORDS
        counts = await asyncio.to_thread(count_houses, "" if everywhere else ctx.channel.name)
        if not counts:
            where = "" if everywhere else " deste canal"
            return await ctx.reply(f"ninguém{where} passou pelo Chapéu Seletor ainda, use {ctx.prefix}chapeu")
        ranking = sorted(HOUSES, key=lambda house: (-counts[house], HOUSES[house][0]))
        entries = " | ".join(f"{house_name(house)} {counts[house]}" for house in ranking)
        title = "casas de todos os canais" if everywhere else "casas do canal"
        path = "ranking/casas" + ("" if everywhere else f"?canal={ctx.channel.name}")
        return await ctx.reply(f"{title}: {entries}{ranking_link(path)}")

    async def house_of_user(self, ctx: Context, name: str) -> None:
        if name in ("eu", "me", "minha", ctx.author.name):
            house = await asyncio.to_thread(house_of, ctx.author.id)
            if not house:
                return await ctx.reply(f"você ainda não passou pelo Chapéu Seletor, use {ctx.prefix}chapeu")
            return await ctx.reply(f"você é da {house_name(house)}")
        if name == self.bot.nick:
            return await ctx.reply("o Chapéu Seletor travou na minha cabeça de metal, sou de todas as casas 🤖")
        twitch_user = await self.bot.fetch_user(name)
        if not twitch_user:
            return await ctx.reply(f"não achei ninguém chamado @{name} na Twitch")
        user = await asyncio.to_thread(UserModel.get_or_none, twitch_user.id)
        if user and user.settings and not user.settings.mention:
            return await ctx.reply("esse usuário optou por não permitir ser mencionado")
        house = await asyncio.to_thread(house_of, twitch_user.id)
        if not house:
            return await ctx.reply(f"@{name} ainda não passou pelo Chapéu Seletor, é só usar {ctx.prefix}chapeu")
        return await ctx.reply(f"@{name} é da {house_name(house)}")

    @helper("veja espécie, planeta natal e episódios de um personagem de Star Wars")
    @usage("para usar: %sw <personagem>")
    @cooldown(rate=3, per=15, bucket=Bucket.member)
    @command(aliases=["starwars"])
    async def sw(self, ctx: Context, *, name: str = "") -> None:
        if not name.strip():
            return await ctx.reply(f"para usar: {ctx.prefix}sw <personagem>")
        person = await self.sw_api.find(name)
        if not person:
            return await ctx.reply("não achei esse personagem de Star Wars (só tem os episódios I a VI)")
        return await ctx.reply(await self.sw_api.describe(person))

    @helper("descubra a cor do sabre de luz de alguém")
    @usage("para usar: %sabre <nome_do_usuario|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["sabredeluz", "lightsaber"])
    async def sabre(self, ctx: Context, name: Username = "") -> None:
        name = name or ctx.author.name
        if name == self.bot.nick:
            return await ctx.reply("meu sabre de luz é um cabo USB")
        if name != ctx.author.name:
            user = await self.bot.fetch_user_db(name)
            if user and user.settings and not user.settings.mention:
                return await ctx.reply("esse usuário optou por não permitir ser mencionado")
        color, emoji, comment = saber_color(name)
        whose = "seu sabre de luz" if name == ctx.author.name else f"o sabre de luz de @{name}"
        return await ctx.reply(f"{whose} é {color} {emoji}: {comment}")


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Fandom(bot))
