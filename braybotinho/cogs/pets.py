# -*- coding: utf-8 -*-
import asyncio

from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Username, Bucket, Cog, Context, cooldown, command, helper, usage
from braybotinho.ext.i18n import DEFAULT, current_language, tr
from braybotinho.services import petpat
from braybotinho.utils.convert import json_to_dict
from braybotinho.utils.rand import random_sort
from braybotinho.utils.time import datetime, timeago, timedelta

PETS = json_to_dict("braybotinho//data//pets.json")


def _some_pets(pets: list[str], most: int = 300) -> str:
    """Quantos couberem: com pets demais, o que vem depois ficaria fora da mensagem."""
    text = " ".join(pets)
    while len(text) > most:
        pets = pets[:-1]
        text = " ".join(pets) + "..."
    return text


def _how_long(seconds: int) -> str:
    """"12 minutos", ou "40 segundos" no último minuto. Arredonda para cima, para ninguém voltar cedo demais."""
    seconds = -(-seconds // 60) * 60 if seconds >= 60 else max(1, seconds)
    start = datetime(2000, 1, 1)
    return timeago(start, now=start + timedelta(seconds=seconds)).humanize(translate=True)


class Pet(Cog):
    """Pets

    Use cookies para adquirir pets das mais diferentes espécies
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot

    @staticmethod
    def _petlist(*, limit: int = 6) -> list[dict]:
        seed = datetime.utcnow().toordinal()
        pets = random_sort(list(PETS.copy().values()), seed=seed)
        pets = list(sorted(pets[:limit], key=lambda k: k["price"]))
        return pets

    @helper("veja os pets de alguém")
    @usage("para usar: %pet <nome_do_usuario|autor>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["pets"])
    async def pet(self, ctx: Context, name: Username = "") -> None:
        name = name or ctx.author.name
        if name == self.bot.nick:
            return await ctx.reply(tr("eu tenho todos os pets, e ofereço alguns pra vocês"))
        if name == ctx.author.name:
            user = ctx.user
        else:
            user = await self.bot.fetch_user_db(name)
            if not user:
                return await ctx.reply(tr("@{name} ainda não foi registrado (não usou nenhum comando)", name=name))
        if user.settings and not user.settings.mention:
            return await ctx.reply(tr("esse usuário optou por não permitir ser mencionado"))
        mention = tr("você") if name == ctx.author.name else f"@{name}"
        if user.pets:
            pets = " ".join([f'{pet} {PETS[pet.specie]["emoji"]}' for pet in user.pets])
            return await ctx.reply(tr("{mention} possui {pets}", mention=mention, pets=pets))
        if name == ctx.author.name:
            return await ctx.reply(tr("adquira um dos pets disponíveis ({prefix}petlist) em troca de cookies", prefix=ctx.prefix))
        return await ctx.reply(tr("{mention} não possui nenhum pet", mention=mention))

    @helper("adquira um dos pets disponíveis na loja (%petlist)")
    @usage("para usar: %petbuy <especie_do_pet>")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command()
    async def petbuy(self, ctx: Context, specie: Username) -> None:
        if ctx.user.pets and len(ctx.user.pets) >= 3:
            return await ctx.reply(tr("você já possui a quantidade máxima de pets"))
        if not ctx.user.cookies:
            return await ctx.reply(tr("comece a estocar cookies para adquirir um pet ({prefix}stock)", prefix=ctx.prefix))
        for pet in self._petlist():
            if pet["specie"] == specie.lower():
                price = pet["price"]
                emoji = pet["emoji"]
                if ctx.user.cookies.stocked < price:
                    return await ctx.reply(tr("estoque {price} cookies para adquirir {specie}", price=price, specie=specie))
                if ctx.user.update_cookie(consume=price):
                    ctx.user.add_pet(specie=specie)
                    return await ctx.reply(tr("você adquiriu {specie} {emoji} por {price} cookies, agora dê um nome ({prefix}petname)", specie=specie, emoji=emoji, price=price, prefix=ctx.prefix))
        else:
            return await ctx.reply(tr("escolha um dos pets disponíveis hoje ({prefix}petlist)", prefix=ctx.prefix))

    @helper("dê um nome para o seu pet")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command()
    async def petname(self, ctx: Context) -> None:
        if not ctx.user.pets:
            return await ctx.reply(tr("você não tem pets para dar nome"))
        if len(ctx.user.pets) > 1:
            pets = [f"{pet}" for pet in ctx.user.pets]
            numbers = [f"{x + 1}" for x in range(len(pets))]
            check = lambda message: (
                message.author
                and message.author.id == ctx.author.id
                and message.channel.name == ctx.channel.name
                and message.content.lower() in (pets + numbers)
            )
            pets_str = ", ".join(pets)
            numbers_str = "/".join(numbers)
            await ctx.reply(tr("qual dos pets você quer nomear: {pets} ({numbers})?", pets=pets_str, numbers=numbers_str))
            try:
                response = await self.bot.wait_for_message(check, timeout=30)
            except Exception:
                return None
            else:
                message = response
                option = message.content.lower()
                if option in numbers:
                    option = pets[int(option) - 1]
                pet = [pet for pet in ctx.user.pets if f"{pet}" == option][0]
        else:
            pet = ctx.user.pets[0]
        check = lambda message: (
            message.author
            and message.author.id == ctx.author.id
            and message.channel.name == ctx.channel.name
        )
        await ctx.reply(tr("qual nome você quer dar para {pet}?", pet=pet))
        try:
            response = await self.bot.wait_for_message(check, timeout=60)
        except Exception:
            return None
        else:
            message = response
            name = message.content.split()[0][:32]
            ctx.user.update_pet(pet, name=name)
            await ctx.reply(tr("agora você tem um pet chamado {name}", name=name))

    @helper("faça carinho nos seus pets ou, se não tiver nenhum, chame um visitante do jogo PetPat para o chat: quem conversar enquanto ele está ganha uma visita no jogo")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command()
    async def petpat(self, ctx: Context) -> None:
        # toda resposta leva o endereço do jogo
        if ctx.user and ctx.user.pets:
            pets = _some_pets([f'{pet} {PETS[pet.specie]["emoji"]}' for pet in ctx.user.pets])
            return await ctx.reply(tr("você fez carinho em {pets} Tem mais bichinhos no jogo PetPat: {site}", pets=pets, site=petpat.SITE))
        day = petpat.chat_day()
        until = await asyncio.to_thread(petpat.arrive, ctx.channel.id, ctx.author.id, day)
        if until:
            petpat.stay(self.bot, ctx.channel.id, day, until)
            return await ctx.send(tr(
                "{visitor} veio visitar o chat! 🐾 Quem conversar nos próximos {minutes} minutos e entrar com a Twitch em {site} ganha uma visita no jogo PetPat",
                visitor=petpat.visitor_of(day), minutes=petpat.MINUTES, site=petpat.SITE,
            ))
        if petpat.visited(ctx.channel.id):
            return await ctx.reply(tr("a visita do PetPat ainda está no chat 🐾 Quem conversar até ela ir embora e entrar com a Twitch em {site} ganha uma visita no jogo", site=petpat.SITE))
        return await ctx.reply(tr("a visita de hoje já foi embora, amanhã tem outra 🐾 Enquanto isso, conheça o jogo PetPat: {site}", site=petpat.SITE))

    @helper("pesque até 3 peixes a cada 15 minutos para a sua coleção no jogo PetPat; é preciso ter entrado nele com a Twitch")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command(aliases=["fish"])
    async def pescar(self, ctx: Context) -> None:
        # toda resposta leva o endereço do jogo
        caught = await petpat.fish(ctx.author.id)
        if caught is None:
            return await ctx.reply(tr("os peixes não querem saber de anzol agora 🎣 Tente de novo daqui a pouco. Enquanto isso, conheça o jogo PetPat: {site}", site=petpat.SITE))
        if not caught["known"]:
            return await ctx.reply(tr("para pescar aqui, a sua Twitch precisa estar conectada ao jogo PetPat 🎣 Entre com ela em {site} e use {prefix}pescar de novo", site=petpat.SITE, prefix=ctx.prefix))
        most, minutes, left = caught["most"], caught["minutes"], caught["left"]
        wait = _how_long(caught["wait"])
        found = caught["fish"]
        if not found:
            return await ctx.reply(tr(
                "calma, os peixes estão descansando 🎣 São até {most} a cada {minutes} minutos, e você pode pescar de novo em {wait}. Enquanto isso, dá para pescar no jogo PetPat: {site}",
                most=most, minutes=minutes, wait=wait, site=petpat.SITE,
            ))
        fish = found.get(current_language()) or found[DEFAULT]
        rarities = {"common": tr("comum"), "uncommon": tr("incomum"), "rare": tr("raro"), "legendary": tr("lendário")}
        rarity = rarities.get(found["rarity"], found["rarity"])
        catch = tr("você pescou: {fish} ({rarity})! 🎣", fish=fish, rarity=rarity)
        if found.get("size"):  # o programa das contas de antes da 1.86 não mede
            size = f'{found["size"]:g}'
            catch += " " + tr("Mede {size} cm, tamanho {rarity}.", size=size if current_language() == "en" else size.replace(".", ","), rarity=rarities.get(found.get("sized"), rarities["common"]))
        if left:
            rest = tr("Dá para pescar mais {left} agora (até {most} a cada {minutes} minutos).", left=left, most=most, minutes=minutes)
        else:
            rest = tr("Você pode pescar de novo em {wait} (até {most} a cada {minutes} minutos).", wait=wait, most=most, minutes=minutes)
        if caught["prize"]:
            home = tr("O peixe e as moedas vão para o seu abrigo no jogo PetPat: {site}", site=petpat.SITE)
        else:
            home = tr("O peixe vai para o seu abrigo no jogo PetPat: {site}", site=petpat.SITE)
        return await ctx.reply(f"{catch} {rest} {home}")

    @helper("devolva um pet em troca de parte da quantia que gastou")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command()
    async def petsell(self, ctx: Context) -> None:
        if not ctx.user.pets:
            return await ctx.reply(tr("você não tem pets para vender"))
        if len(ctx.user.pets) > 1:
            pets = [f"{pet}" for pet in ctx.user.pets]
            numbers = [f"{x + 1}" for x in range(len(pets))]
            check = lambda message: (
                message.author
                and message.author.id == ctx.author.id
                and message.channel.name == ctx.channel.name
                and message.content.lower() in (pets + numbers)
            )
            pets_str = ", ".join(pets)
            numbers_str = "/".join(numbers)
            await ctx.reply(tr("qual dos pets você quer vender: {pets} ({numbers})?", pets=pets_str, numbers=numbers_str))
            try:
                response = await self.bot.wait_for_message(check, timeout=30)
            except Exception:
                return None
            else:
                message = response
                option = message.content.lower()
                if option in numbers:
                    option = pets[int(option) - 1]
                pet = [pet for pet in ctx.user.pets if f"{pet}" == option][0]
        else:
            pet = ctx.user.pets[0]
            check = lambda message: (
                message.author
                and message.author.id == ctx.author.id
                and message.channel.name == ctx.channel.name
                and message.content.lower() in ("sim", "s", "yes", "y", "não", "nao", "no", "n")
            )
            await ctx.reply(tr("tem certeza que você quer vender {pet}?", pet=pet))
            try:
                response = await self.bot.wait_for_message(check, timeout=30)
            except Exception:
                return None
            else:
                message = response
                option = message.content.lower()
                if option.startswith("n"):
                    return await ctx.reply(tr("boa escolha"))
        price = PETS[pet.specie]["price"]
        earnings = price // 2
        ctx.user.remove_pet(pet)
        if ctx.user.update_cookie(earnings=earnings):
            return await ctx.reply(tr("você se livrou do seu pet e recebeu {earnings} cookies, parabéns, você é um péssimo ser humano!", earnings=earnings))

    @helper("veja os pets disponíveis para adquirir")
    @cooldown(rate=3, per=10, bucket=Bucket.member)
    @command()
    async def petlist(self, ctx: Context) -> None:
        pets = ", ".join([f'{pet["specie"]} ({pet["price"]})' for pet in self._petlist()])
        return await ctx.reply(tr("pets disponíveis (adquira com {prefix}petbuy): {pets}", prefix=ctx.prefix, pets=pets))


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Pet(bot))
