# -*- coding: utf-8 -*-
import asyncio

from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Username, Bucket, Cog, Context, cooldown, command, helper, usage
from braybotinho.cogs.interact import ranking_link, with_badge
from braybotinho.models.user import UserModel
from braybotinho.utils.convert import json_to_dict
from braybotinho.utils.rand import random_choice, random_choices, random_number
from braybotinho.utils.time import timeago, timedelta

CLASSES = json_to_dict("braybotinho//data//classes.json")
DUNGEONS = json_to_dict("braybotinho//data//dungeons.json")
ANSWER_GRACE = 5  # segundos em que um "%ed 1" logo depois da resposta não abre outra dungeon


class Dungeon(Cog):
    """Dungeon

    Participe de um mini RPG com os outros usuários, escolha sua classe e aumente seu nível
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot
        self.waiting: set[tuple[str, str]] = set()  # (canal, id) de quem tem uma pergunta da dungeon em aberto
        self.answered: dict[tuple[str, str], float] = {}  # (canal, id) -> quando respondeu a última pergunta

    async def ask(self, ctx: Context, question: str, accepted) -> str | None:
        """Faz a pergunta e espera a resposta só de quem chamou o comando, nesse canal (None se não responder em 60s).

        Enquanto a pergunta estiver em aberto, outro %ed ou %fed dessa pessoa (como responder "%ed 1") não abre
        outra dungeon por cima: a resposta vale só para a pergunta que já foi feita.
        """
        key = (ctx.channel.name, str(ctx.author.id))
        check = lambda message: (
            message.author
            and str(message.author.id) == key[1]
            and message.channel.name == ctx.channel.name
            and accepted(message.content.strip())
        )
        self.waiting.add(key)
        try:
            await ctx.reply(question)
            message = await self.bot.wait_for_message(check, timeout=60)
        except Exception:
            return None
        finally:
            self.waiting.discard(key)
        self.answered[key] = asyncio.get_running_loop().time()
        return message.content.strip()

    def busy(self, ctx: Context) -> bool:
        """Tem pergunta em aberto, ou acabou de responder com "%ed 1" (que também chega aqui como um comando novo)."""
        key = (ctx.channel.name, str(ctx.author.id))
        recent = asyncio.get_running_loop().time() - self.answered.get(key, float("-inf")) < ANSWER_GRACE
        return key in self.waiting or recent

    async def choose_class(self, ctx: Context) -> bool:
        """Escolha da classe (e da nova classe no nível 30). False se a pessoa não respondeu."""
        if not ctx.user.dungeons:
            option = await self.ask(
                ctx, "antes de continuar, você quer ser um guerreiro(a), arqueiro(a) ou mago(a)?",
                lambda text: text.lower() in ("guerreiro", "arqueiro", "mago", "guerreira", "arqueira", "maga"),
            )
            if option is None:
                return False
            option = option.lower()
            main_class = [key for key, value in CLASSES.items() if value[0].lower() == option][0]
            ctx.user.update_dungeon(main_class=main_class)
            _class = CLASSES[ctx.user.dungeons._class][min(ctx.user.dungeons.level, 60) // 10]
            await ctx.reply(f"agora você é um {_class}")

        if ctx.user.dungeons.main_class and not ctx.user.dungeons.sub_class and ctx.user.dungeons.level >= 30:
            i = list(CLASSES).index(ctx.user.dungeons._class)
            class_1 = CLASSES[list(CLASSES)[i]]
            class_2 = CLASSES[list(CLASSES)[i + 1]]
            options = (class_1[3].title(), class_2[3].title())
            option = await self.ask(
                ctx, f"antes de continuar, você deve escolher sua nova classe: {options[0]} ou {options[1]}?",
                lambda text: text.title() in options,
            )
            if option is None:
                return False
            option = option.lower()
            main_class = [key for key, value in CLASSES.items() if value[3].lower() == option][0]
            ctx.user.update_dungeon(main_class=main_class)
            _class = CLASSES[ctx.user.dungeons._class][min(ctx.user.dungeons.level, 60) // 10]
            await ctx.reply(f"agora você é um {_class}")
        return True

    @helper("entre na dungeon, faça sua escolha e adquira experiência")
    @cooldown(rate=2, per=30, bucket=Bucket.member)
    @command(aliases=["ed", "dungeon"])
    async def enterdungeon(self, ctx: Context, *, content: str = "") -> None:
        if self.busy(ctx):  # já tem uma pergunta em aberto: o "%ed 1" vale como resposta dela
            return None
        if not await self.choose_class(ctx):
            return None

        if (
            timeago(ctx.user.dungeons.updated_on).total_in_seconds() < 10800
            and ctx.user.dungeons.created_on.isoformat()[:18] != ctx.user.dungeons.updated_on.isoformat()[:18]
        ):
            delta = timeago(ctx.user.dungeons.updated_on + timedelta(seconds=10800), reverse=True).humanize()
            return await ctx.reply(f"aguarde {delta} para entrar em outra dungeon ⌛")

        i = random_number(min=0, max=len(DUNGEONS) - 1)
        dungeon = DUNGEONS[i]
        answers = {"1": "1", "2": "2"}
        for alias in ("ed", "enterdungeon", "dungeon"):
            answers.update({f"{ctx.prefix}{alias} 1": "1", f"{ctx.prefix}{alias} 2": "2"})
        option = await self.ask(
            ctx, f'{dungeon["quote"]} você quer {dungeon["1"]["option"]} ou {dungeon["2"]["option"]}? (1 ou 2)',
            lambda text: " ".join(text.lower().split()) in answers,
        )
        if option is None:
            return None
        option = answers[" ".join(option.lower().split())]

        result = random_choices(["win", "lose"], w=(0.66, 0.33))[0]
        if result == "win":
            experience = int(random_number(min=50, max=75) + 3 * ctx.user.dungeons.level)
            if ctx.user.dungeons.experience + experience > 100 * (ctx.user.dungeons.level) + 25 * sum(range(1, ctx.user.dungeons.level + 1)):
                ctx.user.update_dungeon(win=True, experience=experience, level_up=True)
                return await ctx.reply(f"{dungeon[option][result]}! +{experience} XP e alcançou level {ctx.user.dungeons.level} ⬆")
            else:
                ctx.user.update_dungeon(win=True, experience=experience)
                return await ctx.reply(f"{dungeon[option][result]}! +{experience} XP")
        else:
            ctx.user.update_dungeon(defeat=True)
            return await ctx.reply(f"{dungeon[option][result]}! +0 XP")

    @helper("entre na dungeon e adquira experiência sem precisar tomar uma escolha")
    @cooldown(rate=1, per=30, bucket=Bucket.member)
    @command(aliases=["fed", "fd"])
    async def fastdungeon(self, ctx: Context) -> None:
        if self.busy(ctx):  # já tem uma pergunta em aberto: o "%ed 1" vale como resposta dela
            return None
        if not await self.choose_class(ctx):
            return None

        if (
            timeago(ctx.user.dungeons.updated_on).total_in_seconds() < 10800
            and ctx.user.dungeons.created_on.isoformat()[:18] != ctx.user.dungeons.updated_on.isoformat()[:18]
        ):
            delta = timeago(ctx.user.dungeons.updated_on + timedelta(seconds=10800), reverse=True).humanize()
            return await ctx.reply(f"aguarde {delta} para entrar em outra dungeon ⌛")

        i = random_number(min=0, max=len(DUNGEONS) - 1)
        dungeon = DUNGEONS[i]
        option = random_choice(["1", "2"])
        result = random_choices(["win", "lose"], w=(0.66, 0.33))[0]
        quote = f'{dungeon["quote"]} você decide {dungeon[option]["option"]}'
        if result == "win":
            experience = int(random_number(min=50, max=75) + 3 * ctx.user.dungeons.level)
            if ctx.user.dungeons.experience + experience > 100 * (ctx.user.dungeons.level) + 25 * sum(range(1, ctx.user.dungeons.level + 1)):
                ctx.user.update_dungeon(win=True, experience=experience, level_up=True)
                return await ctx.reply(f"{quote} e {dungeon[option][result]}! +{experience} XP e alcançou level {ctx.user.dungeons.level} ⬆")
            else:
                ctx.user.update_dungeon(win=True, experience=experience)
                return await ctx.reply(f"{quote} e {dungeon[option][result]}! +{experience} XP")
        else:
            ctx.user.update_dungeon(defeat=True)
            return await ctx.reply(f"{quote} e {dungeon[option][result]}! +0 XP")

    @helper("veja qual o seu level (ou de alguém) e outras estatísticas da dungeon")
    @usage("para usar: %level <nome_do_usuario|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["lvl", "nivel", "nível"])
    async def level(self, ctx: Context, name: Username = "") -> None:
        name = name or ctx.author.name
        if name == self.bot.nick:
            return await ctx.reply("eu apenas crio as dungeons...")
        if name == ctx.author.name:
            user = ctx.user
        else:
            user = await self.bot.fetch_user_db(name)
            if not user:
                return await ctx.reply(f"@{name} ainda não foi registrado (não usou nenhum comando)")
        if user.settings and not user.settings.mention:
            return await ctx.reply("esse usuário optou por não permitir ser mencionado")
        mention = "você" if name == ctx.author.name else f"@{name}"
        if user.dungeons:
            _class = CLASSES[user.dungeons._class][min(user.dungeons.level, 60) // 10]
            winrate = user.dungeons.wins / (user.dungeons.total or 1) * 100
            return await ctx.reply(
                f"{mention} é {_class} (LVL {user.dungeons.level}), com {user.dungeons.total} dungeons "
                f"({user.dungeons.wins} vitórias, {user.dungeons.defeats} derrotas, {winrate:.2f}% winrate) ♦"
            )
        return await ctx.reply(f"{mention} ainda não entrou em nenhuma dungeon")

    @helper("saiba quais são os melhores jogadores da dungeon")
    @usage("para usar: %rank <nivel|vitorias>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["rankdungeon", "topdungeon"])
    async def rank(self, ctx: Context, order_by: str = "") -> None:
        order_by = order_by.strip().lower()
        if order_by in ("", "nivel", "nível", "level", "lvl"):
            column = "level"
        elif order_by in ("vitorias", "vitórias", "wins"):
            column = "wins"
        else:
            return await ctx.reply(f"para usar: {ctx.prefix}rank <nivel|vitorias>")
        top = await asyncio.to_thread(UserModel.top_dungeons, 5, column)
        if not top:
            return await ctx.reply(f"ainda ninguém entrou em uma dungeon, use {ctx.prefix}ed para começar")
        badges = await asyncio.to_thread(UserModel.badges, [row[0] for row in top])
        if column == "level":
            title = "melhores da dungeon"
            entries = [f"{i}º {with_badge(name, badges)} (LVL {level})" for i, (name, level, _, _) in enumerate(top, start=1)]
        else:
            title = "mais vitórias na dungeon"
            entries = [f"{i}º {with_badge(name, badges)} ({wins} vitórias)" for i, (name, _, _, wins) in enumerate(top, start=1)]
        path = "ranking/dungeon" + ("?tipo=vitorias" if column == "wins" else "")
        return await ctx.reply(f"{title}: {' | '.join(entries)} ♦{ranking_link(path)}")


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Dungeon(bot))
