# -*- coding: utf-8 -*-
import asyncio
import hashlib
import json
import random
from datetime import datetime
from zoneinfo import ZoneInfo

from braybotinho import config
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Username, Bucket, Cog, Context, cooldown, command, examples, helper, usage
from braybotinho.ext.i18n import current_language, tr
from braybotinho.utils.convert import str_to_int
from braybotinho.models import shop
from braybotinho.models.user import UserModel
from braybotinho.utils.rand import random_choice


# %boga: (diâmetro máximo em cm, classificação)
BOGA_RANKS = [
    (2, "apertadinho 🔒"),
    (5, "justinho 🤏"),
    (8, "experiente 😳"),
    (11, "folgado 🍩"),
    (13, "arrombado 🕳️"),
]

# %boatos: fonte + fofoca + final, sorteados separadamente (braybotinho/data/boatos.json)
with open("braybotinho/data/boatos.json", encoding="utf-8") as _file:
    BOATOS = {"pt": json.load(_file)}
with open("braybotinho/data/en/boatos.json", encoding="utf-8") as _file:
    BOATOS["en"] = json.load(_file)

# respostas aceitas pelo %fight, nas duas línguas
FIGHT_YES = ("sim", "s", "yes", "y")
FIGHT_NO = ("não", "nao", "n", "no")


# bots comuns na lista de viewers, que nunca são sorteados (além de qualquer nome terminado em "bot")
KNOWN_BOTS = {
    "nightbot", "streamelements", "streamlabs", "moobot", "fossabot", "wizebot", "soundalerts", "sery_bot",
    "commanderroot", "pokemoncommunitygame", "kofistreambot", "botrixoficial", "blerp", "lurxx", "tangiabot",
    "streamstickers", "frostytoolsdotcom", "own3d", "creatisbot", "anotherttvviewer", "streamholics",
    "lolrankbot", "stay_hydrated_bot",
}
VIEWERS_CACHE = 60  # segundos com a lista de viewers de cada canal guardada


def is_known_bot(name: str) -> bool:
    name = (name or "").lower()
    return name in KNOWN_BOTS or name.endswith("bot") or name.endswith("_bot")


def today() -> str:
    """Data de hoje no fuso do bot: o %love e o %hate mudam à meia-noite."""
    return datetime.now(ZoneInfo(config.timezone)).date().isoformat()


def daily_percentage(key: str) -> int:
    """0 a 100, fixo durante o dia para a mesma chave e bem diferente de um dia para o outro."""
    digest = hashlib.sha256(f"{key}:{today()}".encode()).hexdigest()
    return int(digest, 16) % 101


def ranking_link(path: str) -> str:
    """Final das mensagens de ranking: o link do ranking completo no site (vazio sem SITE_URL)."""
    return tr(" | ranking completo: {site}/{path}", site=config.site_url.rstrip('/'), path=path) if config.site_url else ""


def with_badge(name: str, badges: dict[str, str]) -> str:
    """Nome com a badge do %setbadge na frente, se a pessoa tiver uma."""
    return f"{badges[name]} {name}" if badges.get(name) else name


# parâmetros aceitos pelos rankings
RANKING_SMALLEST = ("menores", "menor", "min", "inverso", "invertido", "reverso")
RANKING_LARGEST = ("maiores", "maior", "max")
RANKING_GLOBAL = ("geral", "global", "todos", "tudo")


def penis_length(name: str) -> int:
    """5 a 32 cm, sempre o mesmo para o mesmo nome (cálculo do Bobotinho original)."""
    return str_to_int(name) % 28 + 5


def penis_emoji(length: int) -> str:
    return "🤏" if length <= 13 else "🍌" if length <= 19 else "🍆"


def boga_diameter(name: str) -> int:
    """1 a 13 cm; o prefixo faz o resultado não acompanhar o do %penis."""
    return str_to_int(f"boga:{name}") % 13 + 1


def boga_rank(diameter: int) -> str:
    return next((rank for limit, rank in BOGA_RANKS if diameter <= limit), BOGA_RANKS[-1][1])


GRELO_RANKS = [
    (2, "tímido 🙈"),
    (4, "discreto 🤏"),
    (6, "na média 😌"),
    (8, "avantajado 😳"),
    (10, "gigante 🌋"),
    (12, "maior que meu pau 🤯"),
]


def grelo_length(name: str) -> int:
    """1 a 12 cm; o prefixo faz o resultado não acompanhar o do %penis e o do %boga."""
    return str_to_int(f"grelo:{name}") % 12 + 1


def grelo_rank(length: int) -> str:
    return next(rank for limit, rank in GRELO_RANKS if length <= limit)


BICEPS_RANKS = [
    (26, "frango 🐔"),
    (33, "normal 🙂"),
    (40, "marombeiro 💪"),
    (47, "bombado 🏋️"),
    (55, "monstro 🦍"),
]


def biceps_size(name: str) -> int:
    """20 a 55 cm de circunferência; o prefixo faz o resultado não acompanhar os outros comandos."""
    return str_to_int(f"biceps:{name}") % 36 + 20


def biceps_rank(size: int) -> str:
    # quem comprou centímetros na %loja pode passar do maior limite: continua "monstro"
    return next((rank for limit, rank in BICEPS_RANKS if size <= limit), BICEPS_RANKS[-1][1])


# medida de cada comando que a %loja muda (sem o que a pessoa comprou)
BASE_MEASURES = {"penis": penis_length, "biceps": biceps_size, "boga": boga_diameter}


def bought(cm: int) -> str:
    """Final da resposta quando a medida tem centímetros da %loja."""
    return f" ({cm:+d}cm da loja)" if cm else ""


def with_bonuses(kind: str, measure):
    """A medida do ranking somando o que cada um comprou na %loja."""
    extra = shop.bonuses(kind)
    return lambda name: measure(name) + extra.get(name, 0)


class Interact(Cog):
    """Interação

    Comandos divertidos para interagir com outros usuários
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot
        self.fights = {}
        self._viewers: dict[str, tuple[float, dict[str, str]]] = {}  # canal -> (quando, {id: nome}), do %boatos

    @helper("desafie alguém para lutar")
    @usage("para usar: %fight <nome_do_usuario>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["luta", "briga"])
    async def fight(self, ctx: Context, name: Username) -> None:
        if name == self.bot.nick:
            return await ctx.reply(tr("você nunca conseguiria me derrotar..."))
        if name == ctx.author.name:
            return await ctx.reply(tr("você iniciou uma luta interna..."))
        if self.fights.get(name):
            return await ctx.reply(tr("@{name} já está sendo desafiado por @{rival}", name=name, rival=self.fights[name]))

        try:
            self.fights[name] = ctx.author.name
            check = lambda message: (
                message.author
                and message.author.name == name
                and message.channel.name == ctx.channel.name
                and message.content.lower() in FIGHT_YES + FIGHT_NO
            )
            await ctx.reply(tr("desafiou @{name} para uma luta! @{name} você aceita? (sim/não)", name=name))
            response = await self.bot.wait_for_message(check, timeout=30)
            message = response
            if message.content.lower() in FIGHT_YES:
                result = random_choice(
                    [
                        tr("@{name} acaba com @{author}!", name=name, author=ctx.author.name),
                        tr("@{name} deixa @{author} desacordado!", name=name, author=ctx.author.name),
                        tr("@{name} derrota @{author} facilmente!", name=name, author=ctx.author.name),
                        tr("@{name} espanca @{author} sem piedade!", name=name, author=ctx.author.name),
                        tr("@{name} não dá chances para @{author} e vence!", name=name, author=ctx.author.name),
                        tr("@{name} quase perde, mas derruba @{author}!", name=name, author=ctx.author.name),
                        tr("@{name} vence a luta contra @{author}!", name=name, author=ctx.author.name),
                        tr("@{name} vence @{author} com dificuldades!", name=name, author=ctx.author.name),
                        tr("@{name} vence @{author} em uma luta acirrada!", name=name, author=ctx.author.name),
                        tr("@{name} vence @{author} facilmente!", name=name, author=ctx.author.name),
                        tr("@{author} acaba com @{name}!", author=ctx.author.name, name=name),
                        tr("@{author} deixa @{name} desacordado!", author=ctx.author.name, name=name),
                        tr("@{author} derrota @{name} facilmente!", author=ctx.author.name, name=name),
                        tr("@{author} espanca @{name} sem piedade!", author=ctx.author.name, name=name),
                        tr("@{author} não dá chances para @{name} e vence!", author=ctx.author.name, name=name),
                        tr("@{author} quase perde, mas derruba @{name}!", author=ctx.author.name, name=name),
                        tr("@{author} vence a luta contra @{name}!", author=ctx.author.name, name=name),
                        tr("@{author} vence @{name} com dificuldades!", author=ctx.author.name, name=name),
                        tr("@{author} vence @{name} em uma luta acirrada!", author=ctx.author.name, name=name),
                        tr("@{author} vence @{name} facilmente!", author=ctx.author.name, name=name),
                    ]
                )
                await ctx.send(result)
            elif message.content.lower() in FIGHT_NO:
                await ctx.send(tr("@{name} recusou o desafio contra @{author} LUL", name=name, author=ctx.author.name))
        except Exception:
            await ctx.reply(tr("@{name} não respondeu ao seu desafio a tempo", name=name))
        finally:
            self.fights.pop(name)

    @helper("dê um abraço em alguém do chat")
    @usage("para usar: %hug <nome_do_usuario>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["abraco", "abraço"])
    async def hug(self, ctx: Context, name: Username) -> None:
        if name == self.bot.nick:
            return await ctx.reply("🤗")
        if name == ctx.author.name:
            return await ctx.reply(tr("você tentou se abraçar..."))
        return await ctx.reply(tr("você abraçou @{name} 🤗", name=name))

    @helper("dê um beijinho em alguém do chat")
    @usage("para usar: %kiss <nome_do_usuario>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["beijo"])
    async def kiss(self, ctx: Context, name: Username) -> None:
        if name == self.bot.nick:
            return await ctx.reply("😳")
        if name == ctx.author.name:
            return await ctx.reply(tr("você tentou se beijar..."))
        return await ctx.reply(tr("você deu um beijinho em @{name} 😚", name=name))

    @helper("veja quanto de amor existe entre o ship de duas pessoas")
    @usage("para usar: %love <nome_do_usuario_1> <nome_do_usuario_2|autor>")
    @examples(
        ("%love fulano", "o amor entre você e o fulano"),
        ("%love fulano ciclano", "o amor entre duas outras pessoas"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["ship", "amor"])
    async def love(self, ctx: Context, name1: Username, name2: Username = "") -> None:
        if not name2:
            name1, name2 = ctx.author.name, name1
        if name1 == name2:
            return await ctx.reply(tr("uma pessoa não pode ser shipada com ela mesma..."))

        ship, percentage = self.ship(name1, name2)
        emojis = ["😭", "😥", "💔", "😢", "😐", "😊", "❤", "💕", "💘", "😍", "PogChamp ❤"]
        emoji = emojis[round(percentage / 10)]
        return await ctx.reply(tr("@{name1} & @{name2}: {ship} com {percentage}% de amor {emoji}", name1=name1, name2=name2, ship=ship, percentage=percentage, emoji=emoji))

    @helper("veja quanto de ódio existe entre duas pessoas")
    @usage("para usar: %hate <nome_do_usuario_1> <nome_do_usuario_2|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["odio", "ódio", "rivalidade"])
    async def hate(self, ctx: Context, name1: Username, name2: Username = "") -> None:
        if not name2:
            name1, name2 = ctx.author.name, name1
        if name1 == name2:
            return await ctx.reply(tr("ninguém consegue se odiar tanto assim... né?"))
        if self.bot.nick in (name1, name2):
            return await ctx.reply(tr("eu não odeio ninguém, sou só um bot 🤖"))
        # a ordem dos nomes não importa, e o valor muda todo dia (fica fixo durante o dia)
        pair = ":".join(sorted((name1, name2)))
        percentage = daily_percentage(f"hate:{pair}")
        emojis = ["😇", "🙂", "😐", "😒", "😤", "😠", "😡", "🤬", "💢", "🔪", "💀"]
        emoji = emojis[round(percentage / 10)]
        return await ctx.reply(tr("@{name1} & @{name2}: {percentage}% de ódio {emoji}", name1=name1, name2=name2, percentage=percentage, emoji=emoji))

    @staticmethod
    def ship(name1: str, name2: str) -> tuple[str, int]:
        """Nome do casal e a porcentagem de amor (a mesma para o mesmo par durante o dia; muda no dia seguinte)."""
        ship = name1[:len(name1)//2 + 1] + name2[len(name2)//2 + 1:]
        percentage = daily_percentage(f"love:{ship}")
        if ship in ("pchantinho", "discretre"):  # it's love, not manipulation
            percentage = 100
        return ship, percentage

    async def random_chatter(self, ctx: Context, *, viewers: bool = False) -> str:
        """Alguém que falou neste chat nos últimos 10 minutos, menos o autor, o bot e quem usou o %unmention.

        Com `viewers=True`, se ninguém falou, sorteia entre quem está assistindo (lista de viewers da Twitch, que só
        vem quando o bot é moderador do canal), sem os bots conhecidos."""
        recent = self.bot.get_recent_chatters(ctx.channel.id, within=600)
        candidates = list(recent.items())
        if viewers and not any(user_id not in (str(ctx.author.id), str(self.bot.bot_id)) for user_id, _ in candidates):
            candidates = [(user_id, name) for user_id, name in (await self.channel_viewers(ctx)).items()
                          if not is_known_bot(name)]
        candidates = [(user_id, name) for user_id, name in candidates
                      if user_id not in (str(ctx.author.id), str(self.bot.bot_id))]
        random.shuffle(candidates)
        for user_id, name in candidates:
            user = await asyncio.to_thread(UserModel.get_or_none, user_id)
            if user and user.settings and not user.settings.mention:
                continue  # optou por não ser mencionado (%unmention)
            return name
        return ""

    async def channel_viewers(self, ctx: Context) -> dict[str, str]:
        """{id: nome} de quem está conectado ao chat, guardado por 1 minuto; vazio se o bot não for moderador."""
        key = str(ctx.channel.id)
        if getattr(ctx, "platform", "twitch") != "twitch":  # a lista de viewers da Kick não está na API pública
            return {}
        cached = self._viewers.get(key)
        now = asyncio.get_running_loop().time()
        if cached and now - cached[0] < VIEWERS_CACHE:
            return cached[1]
        found: dict[str, str] = {}
        try:
            broadcaster = self.bot.create_partialuser(ctx.channel.id, ctx.channel.name)
            chatters = await broadcaster.fetch_chatters(moderator=self.bot.bot_id, token_for=self.bot.bot_id, max_results=1000)
            async for user in chatters.users:
                found[str(user.id)] = user.name
        except Exception:  # sem moderador ou sem a permissão moderator:read:chatters: fica só com o chat
            found = {}
        self._viewers[key] = (now, found)
        return found

    @helper("sorteie alguém do chat e espalhe uma fofoca (inventada!) sobre a pessoa")
    @usage("para usar: %boatos [nome_do_usuario]")
    @examples(
        ("%boatos", "uma fofoca sobre alguém que falou no chat nos últimos 10 minutos; com o chat quieto, sobre alguém que está assistindo (se o bot for moderador)"),
        ("%boatos @fulano", "uma fofoca sobre fulano"),
    )
    @cooldown(rate=1, per=30, bucket=Bucket.member)
    @command(aliases=["boato", "fofoca", "fofocas", "rumor", "gossip"])
    async def boatos(self, ctx: Context, name: Username = "") -> None:
        if name == self.bot.nick:
            return await ctx.reply(tr("dizem que eu sou um bot... mas isso é só boato 🤖"))
        if name and name != ctx.author.name and getattr(ctx, "platform", "twitch") == "twitch":
            twitch_user = await self.bot.fetch_user(name)
            if not twitch_user:
                return await ctx.reply(tr("não achei ninguém chamado @{name} na Twitch", name=name))
            user = await asyncio.to_thread(UserModel.get_or_none, twitch_user.id)
            if user and user.settings and not user.settings.mention:
                return await ctx.reply(tr("esse usuário optou por não permitir ser mencionado"))
        name = name or await self.random_chatter(ctx, viewers=True)
        if not name:
            return await ctx.reply(tr("o chat está quieto demais, não tem ninguém para virar fofoca agora 🤫"))
        boatos = BOATOS[current_language()]
        source = random.choice(boatos["fontes"])
        fact = random.choice(boatos["fatos"]).format(nome=name)
        ending = random.choice(boatos["finais"])
        return await ctx.reply(f"{source} {fact}{ending}")

    @helper("deslize no chat e veja com quem você dá match")
    @cooldown(rate=1, per=30, bucket=Bucket.member)
    @command(aliases=["match", "crush"])
    async def tinder(self, ctx: Context) -> None:
        name = await self.random_chatter(ctx)
        if not name:
            return await ctx.reply(tr("não tem ninguém no chat para dar match agora... tente quando o chat estiver mais animado 🥲"))

        ship, percentage = self.ship(ctx.author.name, name)
        if percentage == 100:
            return await ctx.reply(tr("SUPER LIKE! você e @{name} são almas gêmeas: {ship} com {percentage}% 💖✨", name=name, ship=ship, percentage=percentage))
        if percentage >= 50:
            return await ctx.reply(tr("é um match! você e @{name} formam {ship}, com {percentage}% de compatibilidade 💘", name=name, ship=ship, percentage=percentage))
        return await ctx.reply(tr("você deu like em @{name}, mas não rolou match ({percentage}%)... próximo! 💔", name=name, percentage=percentage))

    @helper("faça carinho em alguém do chat")
    @usage("para usar: %pat <nome_do_usuario>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["cafune", "cafuné"])
    async def pat(self, ctx: Context, name: Username) -> None:
        if name == self.bot.nick:
            return await ctx.reply("😊")
        if name == ctx.author.name:
            return await ctx.reply(tr("você tentou fazer cafuné em si mesmo..."))
        return await ctx.reply(tr("você fez cafuné em @{name} 😊", name=name))

    @helper("é... é isso mesmo")
    @usage("para usar: %penis <nome_do_usuario|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command()
    async def penis(self, ctx: Context, name: Username = "") -> None:
        name = name or ctx.author.name
        if name == self.bot.nick:
            return await ctx.reply("eu só tenho pen drive")
        if ctx.user:  # quem usa o comando entra no %rankpenis
            await asyncio.to_thread(ctx.user.join_ranking, "penis", ctx.channel.name)
        extra = await asyncio.to_thread(shop.bonus_by_name, "penis", name)
        length = penis_length(name) + extra
        emoji = penis_emoji(length)
        mention = "você" if name == ctx.author.name else f"@{name}"
        return await ctx.reply(f"{mention} tem {length}cm {emoji}{bought(extra)}")

    @helper("descubra o diâmetro da boga de alguém, de apertadinho a arrombado")
    @usage("para usar: %boga <nome_do_usuario|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["toba"])
    async def boga(self, ctx: Context, name: Username = "") -> None:
        name = name or ctx.author.name
        if name == self.bot.nick:
            return await ctx.reply("sou um bot, só tenho entrada USB")
        if name != ctx.author.name:
            user = await self.bot.fetch_user_db(name)
            if user and user.settings and not user.settings.mention:
                return await ctx.reply("esse usuário optou por não permitir ser mencionado")
        if ctx.user:  # quem usa o comando entra no %rankboga
            await asyncio.to_thread(ctx.user.join_ranking, "boga", ctx.channel.name)
        # Como no %penis: o valor sai do nome, então é sempre o mesmo para a mesma pessoa
        extra = await asyncio.to_thread(shop.bonus_by_name, "boga", name)
        diameter = boga_diameter(name) + extra
        rank = boga_rank(diameter)
        mention = "você" if name == ctx.author.name else f"@{name}"
        return await ctx.reply(f"{mention} tem {diameter}cm de diâmetro: {rank}{bought(extra)}")

    @helper("descubra o tamanho do grelo de alguém, de tímido a maior que meu pau")
    @usage("para usar: %grelo <nome_do_usuario|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command()
    async def grelo(self, ctx: Context, name: Username = "") -> None:
        name = name or ctx.author.name
        if name == self.bot.nick:
            return await ctx.reply("sou um bot, só tenho botão de power")
        if name != ctx.author.name:
            user = await self.bot.fetch_user_db(name)
            if user and user.settings and not user.settings.mention:
                return await ctx.reply("esse usuário optou por não permitir ser mencionado")
        if ctx.user:  # quem usa o comando entra no %rankgrelo
            await asyncio.to_thread(ctx.user.join_ranking, "grelo", ctx.channel.name)
        length = grelo_length(name)
        mention = "você" if name == ctx.author.name else f"@{name}"
        return await ctx.reply(f"{mention} tem {length}cm de grelo: {grelo_rank(length)}")

    @helper("descubra o tamanho do bíceps de alguém, de frango a monstro")
    @usage("para usar: %biceps <nome_do_usuario|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["bíceps", "braco", "braço"])
    async def biceps(self, ctx: Context, name: Username = "") -> None:
        name = name or ctx.author.name
        if name == self.bot.nick:
            return await ctx.reply("sou um bot, o único peso que eu levanto é o do servidor")
        if name != ctx.author.name:
            user = await self.bot.fetch_user_db(name)
            if user and user.settings and not user.settings.mention:
                return await ctx.reply("esse usuário optou por não permitir ser mencionado")
        if ctx.user:  # quem usa o comando entra no %rankbiceps
            await asyncio.to_thread(ctx.user.join_ranking, "biceps", ctx.channel.name)
        extra = await asyncio.to_thread(shop.bonus_by_name, "biceps", name)
        size = biceps_size(name) + extra
        mention = "você" if name == ctx.author.name else f"@{name}"
        return await ctx.reply(f"{mention} tem {size}cm de bíceps: {biceps_rank(size)}{bought(extra)}")

    async def ranking(self, ctx: Context, order: str, *, kind: str, measure, describe) -> None:
        """Ranking de quem já usou o comando `kind` (menos quem usou %unmention).

        `order`: palavras em qualquer ordem: "maiores" (padrão) ou "menores"/"reverso", e "geral"
        para o ranking de todos os canais (o padrão é só o canal atual).

        Top 5 no chat e, com SITE_URL, o link do ranking completo no site.
        """
        smallest = everywhere = False
        for word in order.lower().split():
            if word in RANKING_SMALLEST:
                smallest = True
            elif word in RANKING_GLOBAL:
                everywhere = True
            elif word not in RANKING_LARGEST:
                return await ctx.reply(f"para usar: {ctx.prefix}rank{kind} <maiores|menores> <geral>")
        channel = "" if everywhere else ctx.channel.name
        title = f"{'menores' if smallest else 'maiores'} {ctx.prefix}{kind} {'(geral)' if everywhere else 'do canal'}"
        names = await asyncio.to_thread(UserModel.ranking_names, kind, channel)
        names = [name for name in names if name != self.bot.nick]
        if kind in BASE_MEASURES:  # soma o que cada um comprou na %loja
            measure = await asyncio.to_thread(with_bonuses, kind, measure)
        if not names:
            where = "" if everywhere else " deste canal"
            return await ctx.reply(f"ainda não tem ninguém no ranking{where}, use {ctx.prefix}{kind} para entrar")
        query = [f"canal={channel}"] if channel else []
        if smallest:
            query.append("ordem=menores")
        path = f"ranking/{kind}" + ("?" + "&".join(query) if query else "")
        # desempate sempre em ordem alfabética
        ranked = sorted(names, key=lambda name: (measure(name) if smallest else -measure(name), name))
        top = 5
        # sem "@" para não notificar todo mundo do ranking
        badges = await asyncio.to_thread(UserModel.badges, ranked[:top])
        entries = " | ".join(
            f"{i}º {with_badge(name, badges)} {describe(measure(name))}" for i, name in enumerate(ranked[:top], start=1)
        )
        return await ctx.reply(f"{title}: {entries}{ranking_link(path)}")

    @helper("veja o ranking dos maiores (ou menores) %penis do bot")
    @usage("para usar: %rankpenis <maiores|menores> <geral>")
    @examples(
        ("%rankpenis", "os maiores deste canal"),
        ("%rankpenis menores", "os menores deste canal"),
        ("%rankpenis geral", "os maiores de todos os canais"),
    )
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["toppenis"])
    async def rankpenis(self, ctx: Context, *, order: str = "") -> None:
        # sem emoji: a Twitch trocou o 🍆 por ":eggplant:" na mensagem do ranking
        await self.ranking(ctx, order, kind="penis", measure=penis_length, describe=lambda cm: f"{cm}cm")

    @helper("veja o ranking das maiores (ou menores) %boga do bot")
    @usage("para usar: %rankboga <maiores|menores> <geral>")
    @examples(
        ("%rankboga", "os maiores deste canal"),
        ("%rankboga menores", "os menores deste canal"),
        ("%rankboga geral", "os maiores de todos os canais"),
    )
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["topboga", "ranktoba", "toptoba"])
    async def rankboga(self, ctx: Context, *, order: str = "") -> None:
        await self.ranking(
            ctx, order, kind="boga", measure=boga_diameter, describe=lambda cm: f"{cm}cm ({boga_rank(cm).split()[0]})"
        )

    @helper("veja o ranking dos maiores (ou menores) %grelo do bot")
    @usage("para usar: %rankgrelo <maiores|menores> <geral>")
    @examples(
        ("%rankgrelo", "os maiores deste canal"),
        ("%rankgrelo menores", "os menores deste canal"),
        ("%rankgrelo geral", "os maiores de todos os canais"),
    )
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["topgrelo"])
    async def rankgrelo(self, ctx: Context, *, order: str = "") -> None:
        await self.ranking(
            ctx, order, kind="grelo", measure=grelo_length, describe=lambda cm: f"{cm}cm ({grelo_rank(cm).rsplit(' ', 1)[0]})"
        )

    @helper("veja o ranking dos maiores (ou menores) %biceps do bot")
    @usage("para usar: %rankbiceps <maiores|menores> <geral>")
    @examples(
        ("%rankbiceps", "os maiores deste canal"),
        ("%rankbiceps menores", "os menores deste canal"),
        ("%rankbiceps geral", "os maiores de todos os canais"),
    )
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["topbiceps"])
    async def rankbiceps(self, ctx: Context, *, order: str = "") -> None:
        await self.ranking(
            ctx, order, kind="biceps", measure=biceps_size, describe=lambda cm: f"{cm}cm ({biceps_rank(cm).rsplit(' ', 1)[0]})"
        )

    @helper("veja a loja de cookies: centímetros a mais ou a menos no %penis, %biceps e %boga (100 cookies cada 1cm)")
    @cooldown(rate=2, per=10, bucket=Bucket.member)
    @command(aliases=["lojinha", "shop"])
    async def loja(self, ctx: Context) -> None:
        items = " | ".join(f"{ctx.prefix}comprar {key} ({item.label.replace('%', ctx.prefix)})" for key, item in shop.ITEMS.items())
        return await ctx.reply(f"loja de cookies, {shop.PRICE_PER_CM} 🍪 cada 1cm: {items}")

    @helper("compre centímetros na %loja com seus cookies, só para você")
    @usage("para usar: %comprar <penis+|penis-|biceps+|biceps-|boga+|boga-> <quantidade>")
    @examples(
        ("%comprar penis+", "aumenta 1cm do seu %penis por 100 cookies"),
        ("%comprar biceps+ 3", "aumenta 3cm do seu %biceps por 300 cookies"),
        ("%comprar diminuir boga", "diminui 1cm da sua %boga"),
    )
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["compra", "buy"])
    async def comprar(self, ctx: Context, *, item: str = "") -> None:
        parsed = shop.parse(item)
        if not parsed:
            return await ctx.reply(f"para usar: {ctx.prefix}comprar <penis+|penis-|biceps+|biceps-|boga+|boga-> <quantidade> (veja a {ctx.prefix}loja)")
        key, amount = parsed
        product = shop.ITEMS[key]
        name = ctx.author.name
        extra = await asyncio.to_thread(shop.bonus, ctx.author.id, product.kind)
        now = BASE_MEASURES[product.kind](name) + extra
        after = now + product.delta * amount
        if not product.minimum <= after <= product.maximum:
            room = (product.maximum - now) if product.delta > 0 else (now - product.minimum)
            if room <= 0:
                limit = "máximo" if product.delta > 0 else "mínimo"
                return await ctx.reply(f"seu {ctx.prefix}{product.kind} já está no {limit} da loja ({now}cm)")
            return await ctx.reply(f"dá para comprar no máximo {room}cm disso, seu {ctx.prefix}{product.kind} está com {now}cm")
        price = shop.PRICE_PER_CM * amount
        stocked = ctx.user.cookies.stocked if ctx.user and ctx.user.cookies else 0
        if stocked < price:
            return await ctx.reply(f"custa {price} cookies e você tem {stocked} estocados ({ctx.prefix}stock para estocar)")
        if not await asyncio.to_thread(ctx.user.update_cookie, consume=price):
            return await ctx.reply("não consegui fazer a compra agora, tente de novo")
        await asyncio.to_thread(shop.add, ctx.author.id, product.kind, product.delta * amount)
        await asyncio.to_thread(ctx.user.join_ranking, product.kind, ctx.channel.name)
        verb = "aumentou" if product.delta > 0 else "diminuiu"
        return await ctx.reply(f"você {verb} {amount}cm por {price} cookies, seu {ctx.prefix}{product.kind} agora tem {after}cm 🛒")

    @helper("dê um tapa em alguém do chat")
    @usage("para usar: %slap <nome_do_usuario>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["tapa"])
    async def slap(self, ctx: Context, name: Username) -> None:
        if name == self.bot.nick:
            return await ctx.reply("vai bater na mãe 😠")
        if name == ctx.author.name:
            return await ctx.reply("você se deu um tapa... 😕")
        return await ctx.reply(f"você deu um tapa em @{name} 👋")

    @helper("coloque alguém do chat na cama para dormir")
    @usage("para usar: %tuck <nome_do_usuario>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command()
    async def tuck(self, ctx: Context, name: Username) -> None:
        if name == self.bot.nick:
            return await ctx.reply("eu não posso dormir agora...")
        if name == ctx.author.name:
            return await ctx.reply("você foi para a cama")
        return await ctx.reply(f"você colocou @{name} na cama 🙂👉🛏")


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Interact(bot))
