# -*- coding: utf-8 -*-
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Bucket, Cog, Context, cooldown, command, helper, usage
from braybotinho.services.cataas import Cataas
from braybotinho.services.translator import Translator
from braybotinho.services.uselessfacts import UselessFacts
from braybotinho.utils.rand import random_choice, random_line_from_txt, random_number


class Rand(Cog):
    """Randômicos

    Comandos resultantes da aleatoriedade que podem ser usados para decidir algo
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot
        self.cataas_api = Cataas()
        self.facts_api = UselessFacts()
        self.translator_api = Translator()

    async def component_teardown(self) -> None:
        await self.cataas_api.close()
        await self.facts_api.close()
        await self.translator_api.close()

    @helper("receba uma probabilidade de 0 a 100")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["%"])
    async def chance(self, ctx: Context) -> None:
        percentage = random_number(max=1000, div=10)
        return await ctx.reply(f"{percentage}%")

    @helper('dê opções separadas por "ou" (ou vírgulas, ou espaço) e uma delas será escolhida')
    @usage("para usar: %choice <list_de_opcoes>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["choose", "pick", "escolha", "escolher"])
    async def choice(self, ctx: Context, *, content: str) -> None:
        content = content.rstrip("?")
        sep = " ou " if " ou " in content else ", " if ", " in content else " " if " " in content else ""
        option = random_choice(content, sep=sep)
        return await ctx.reply(f"eu escolhi: {option}")

    @helper("receba um killer aleatório do Dead by Daylight")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["dbdkiller"])  # %dbd fica reservado para outro comando
    async def killer(self, ctx: Context) -> None:
        # lista em braybotinho/data/killers.txt ("título|nome"), atualizada até The Terrifier (patch 10.3, nov/2026)
        title, _, name = random_line_from_txt("braybotinho//data//killers.txt").partition("|")
        killer = f"{title} ({name})" if name else title
        return await ctx.reply(f"seu killer é {killer} 🔪")

    @helper("jogue uma moeda e veja se deu cara ou coroa")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["coinflip", "cf", "moeda", "caraoucoroa"])
    async def coin(self, ctx: Context) -> None:
        percentage = random_number(max=6000)  # Murray & Teare (1993)
        if percentage > 3000:
            return await ctx.reply("você jogou uma moeda e ela caiu em cara")
        if percentage < 3000:
            return await ctx.reply("você jogou uma moeda e ela caiu em coroa")
        return await ctx.reply("você jogou uma moeda e ela caiu no meio, em pé! PogChamp PogChamp")

    @helper("receba uma piada ou trocadilho")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["joke", "piada", "piadas", "4head", "hahaa"])
    async def randomjoke(self, ctx: Context) -> None:
        joke = random_line_from_txt("braybotinho//data//jokes.txt")
        return await ctx.reply(f"{joke} 4Head")

    @helper("tente vencer no pedra, papel e tesoura")
    @usage("para usar: %jokenpo <pedra|papel|tesoura>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["jokempo"])
    async def jokenpo(self, ctx: Context, choice: str) -> None:
        choice = (
            choice
            .replace("✊", "pedra")
            .replace("✋", "papel")
            .replace("✌️", "tesoura")
            .replace("✌", "tesoura")
        )
        choice = choice.strip().lower()
        beats = {"papel": "pedra", "pedra": "tesoura", "tesoura": "papel"}  # quem vence -> quem perde
        if choice not in beats:
            return await ctx.reply(ctx.command.usage)
        # O original comparava tupla com lista e nunca respondia vitória/derrota (só o empate)
        option = list(beats)[random_number(min=0, max=2)]
        if choice == option:
            return await ctx.reply(f"eu também escolhi {option}, nós empatamos...")
        if beats[choice] == option:
            return await ctx.reply(f"eu escolhi {option}, você deu sorte dessa vez")
        return await ctx.reply(f"eu escolhi {option} e consegui te vencer facilmente")

    @helper("tenha sua pergunta respondida por uma previsão")
    @usage("para usar: %8ball <pergunta>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["8ball", "bola8"])
    async def magicball(self, ctx: Context) -> None:
        predictions = [
            "ao meu ver, sim",
            "com certeza",
            "com certeza não",
            "concentre-se e pergunte novamente",
            "decididamente sim",
            "definitivamente sim",
            "dificilmente",
            "é complicado...",
            "é melhor você não saber",
            "fontes dizem que não",
            "impossível isso acontecer",
            "impossível prever isso",
            "jamais",
            "muito duvidoso",
            "nunca",
            "não",
            "não conte com isso",
            "não é possível prever isso",
            "pergunta nebulosa, tente novamente",
            "pergunte novamente mais tarde...",
            "pode apostar que sim",
            "possivelmente",
            "provavelmente...",
            "sem dúvidas",
            "sim",
            "sinais apontam que sim",
            "talvez",
            "você ainda tem dúvidas?",
            "você não acreditaria...",
        ]
        prediction = random_choice(predictions)
        return await ctx.reply(f"{prediction} 🎱")

    @helper("gere uma cor hexadecimal aleatória")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["rcg"])
    async def randomcolor(self, ctx: Context) -> None:
        color = random_number(max=0xFFFFFF)
        return await ctx.reply(f"aqui está uma cor aleatória: #{color:06X}")

    @helper("gere um número aleatório dentre o intervalo fornecido")
    @usage("para usar: %rng <valor_minimo> <valor_maximo>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["rng", "numero", "número"])
    async def randomnumber(self, ctx: Context, min: int = 1, max: int = 100) -> None:
        if min > max:
            min, max = max, min
        number = random_number(min=min, max=max)
        return await ctx.reply(f"aqui está um número entre {min} e {max}: {number}")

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

    @helper("receba uma foto aleatória de um gatinho triste")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["sadcat", "sc"])
    async def randomsadcat(self, ctx: Context) -> None:
        sadcat = random_line_from_txt("braybotinho//data//sadcats.txt")
        return await ctx.reply(f"https://i.imgur.com/{sadcat} 😿")

    @helper("receba uma foto aleatória de um gatinho")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["gatinho", "cat", "gatos", "randomcat"])
    async def gato(self, ctx: Context) -> None:
        return await ctx.reply(f"{await self.cataas_api.random_cat()} 🐱")

    @helper("role um dado e veja o resultado")
    @usage("para usar: %roll <quantidade_de_dados>d<quantidade_de_lados>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["dice", "dado", "dados"])
    async def roll(self, ctx: Context, content: str = "1d20") -> None:
        dices = content.lower().split("d")
        amount = int(dices[0]) if dices[0] else None
        sides = int(dices[1]) if dices[1] else None
        if not amount:
            return await ctx.reply("especifique a quantidade de dados, <quantidade>d<lados> (ex: 1d20)")
        if not sides:
            return await ctx.reply("especifique a quantidade de lados do dado, <quantidade>d<lados> (ex: 1d20)")
        if amount > 12:
            return await ctx.reply("eu não tenho tantos dados")
        if amount == 0:
            return await ctx.reply("eu não consigo rolar sem dados")
        if amount < 0:
            return await ctx.reply("não tente tirar meus dados de mim")
        if sides > 9999:
            return await ctx.reply("meus dados não tem tantos lados")
        if sides == 1:
            return await ctx.reply(f"um dado de {sides} lado? Esse é um exercício topológico interessante...")
        if sides <= 0:
            return await ctx.reply(f"um dado de {sides} lados? Esse é um exercício topológico interessante...")
        rolls = [random_number(min=1, max=round(sides)) for i in range(round(amount))]
        each = ", ".join([str(roll) for roll in rolls])
        total = sum(rolls)
        if len(rolls) > 1:
            return await ctx.reply(f"você rolou {each} totalizando {total} 🎲")
        return await ctx.reply(f"você rolou {total} 🎲")


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Rand(bot))
