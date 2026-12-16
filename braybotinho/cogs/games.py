# -*- coding: utf-8 -*-
import asyncio
from collections import Counter

from braybotinho import config, logger
from braybotinho.bot import BrayBotinho
from braybotinho.models.user import UserModel
from braybotinho.ext.commands import Bucket, Cog, Context, cooldown, command, helper, usage
from braybotinho.services.dicio import Dicio
from braybotinho.services.genius import Genius
from braybotinho.services.pokeapi import PokeAPI, normalize_name
from braybotinho.services.spotify import Spotify
from braybotinho.utils.convert import str_to_ascii
from braybotinho.utils.rand import random_choice, random_number, random_line_from_txt, random_sort

HANGMAN_WAIT = 60  # segundos que a forca espera por uma letra antes de acabar o jogo
GAME_DENIED_WARN_EVERY = 30  # segundos entre avisos de "só mods podem começar jogos" para a mesma pessoa


class Game(Cog):
    """Jogos

    Comandos para jogar no chat com outros usuários
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot
        self.channels_on_game = []
        self._denied_warned: dict[tuple[str, str], float] = {}
        self.dicio_api = Dicio()
        self.genius_api = Genius(key=config.genius_key)
        self.spotify_api = Spotify(client=config.spotify_client, secret=config.spotify_secret)
        self.poke_api = PokeAPI()

    async def component_teardown(self) -> None:
        await self.dicio_api.close()
        await self.genius_api.close()
        await self.spotify_api.close()
        await self.poke_api.close()

    @Cog.guard()
    async def cog_guard(self, ctx: Context) -> bool:
        """Jogos só começam pelo streamer, pelos moderadores ou pelo dono do bot, a não ser que o painel libere para todos."""
        author = ctx.author
        if author.is_mod or author.is_broadcaster or author.name == config.dev or (config.dev_id and str(author.id) == config.dev_id):
            return True
        channel = self.bot.channels.get(ctx.channel.name)
        if channel and channel.games_everyone:  # o streamer liberou os jogos para todos no painel
            return True
        # avisa em vez de ficar calado, mas no máximo uma vez a cada 30s por pessoa, para não virar spam
        now = asyncio.get_running_loop().time()
        key = (ctx.channel.name, str(author.id))
        if now - self._denied_warned.get(key, -GAME_DENIED_WARN_EVERY) >= GAME_DENIED_WARN_EVERY:
            self._denied_warned[key] = now
            await ctx.reply("só o streamer ou os moderadores podem começar jogos nesse canal")
        return False

    @staticmethod
    def pokemon_hints(poke: dict) -> list[str]:
        """Dicas do "Quem é esse Pokémon?", da mais vaga à quase resposta."""
        name = poke["name"]
        types = "/".join(poke["types"])
        letters = sum(char.isalnum() for char in name)
        shown = iter(range(len(name)))  # mostra uma letra sim, outra não (contando só letras e números)
        masked = "   ".join(
            " ".join(char if not char.isalnum() or next(shown) % 2 == 0 else "_" for char in word) for word in name.split()
        )
        return [
            f"é do tipo {types}, da {poke['generation']}ª geração",
            f"começa com {name[0].upper()} e tem {letters} letras",
            f"está quase: {masked}",
        ]

    @helper("quem é esse Pokémon? descubra pelas dicas (uma por minuto) e ganhe um cookie")
    @cooldown(rate=1, per=15, bucket=Bucket.member)
    @command(aliases=["quemeessepokemon", "qep", "pokequiz", "adivinhapokemon"])
    async def quempokemon(self, ctx: Context) -> None:
        if ctx.channel.name in self.channels_on_game:
            return await ctx.reply("um jogo já está em andamento nesse canal, aguarde ele finalizar")
        self.channels_on_game.append(ctx.channel.name)
        try:
            poke = await self.poke_api.info()
            answer = normalize_name(poke["name"])
            check = lambda message: (
                message.channel.name == ctx.channel.name and normalize_name(message.content) == answer
            )
            hints = self.pokemon_hints(poke)
            await ctx.send(f"@{ctx.author.name} começou: quem é esse Pokémon? ❓ Dica 1: {hints[0]}")
            # 1 minuto entre as dicas e 3 minutos depois da última antes de dar a resposta
            timeouts = (60, 60, 180)
            for number, (hint, timeout) in enumerate(zip([None, *hints[1:]], timeouts), start=1):
                if hint:
                    await ctx.send(f"Dica {number}: {hint}")
                try:
                    message = await self.bot.wait_for_message(check, timeout=timeout)
                except asyncio.TimeoutError:
                    continue
                winner = await asyncio.to_thread(UserModel.get_or_none, message.author.id)
                prize = ""
                if winner and await asyncio.to_thread(winner.update_cookie, earnings=1):
                    prize = " e ganhou 1 cookie 🍪"
                return await ctx.send(f"@{message.author.name} acertou, é o {poke['name']}{prize}! {poke['image']}")
            await ctx.send(f"acabou o tempo! era o {poke['name']} {poke['image']}")
        except Exception as error:
            logger.exception(error)
            await ctx.send("não consegui buscar o Pokémon agora, tente de novo daqui a pouco")
        finally:
            self.channels_on_game.remove(ctx.channel.name)

    @helper(f"jogo da forca, descubra a palavra em até 5 tentativas, com {HANGMAN_WAIT} segundos para cada letra")
    @cooldown(rate=1, per=15, bucket=Bucket.member)
    @command(aliases=["hm", "forca"])
    async def hangman(self, ctx: Context) -> None:
        if ctx.channel.name in self.channels_on_game:
            return await ctx.reply("um jogo já está em andamento nesse canal, aguarde ele finalizar")

        word = random_line_from_txt("braybotinho//data//words.txt")
        hidden_word = "".join([x if x in " -" else "_" for x in word])
        wrongs = {}  # {letter: user, ...}
        corrects = {}  # {letter: user, ...}

        try:
            self.channels_on_game.append(ctx.channel.name)
            await ctx.send(f"@{ctx.author.name} iniciou o jogo da forca, descubram a palavra: {hidden_word}")

            check = lambda message: (
                message.channel.name == ctx.channel.name
                and len(message.content) == 1
                and message.content.isalpha()
                and message.content.lower() not in corrects
                and message.content.lower() not in wrongs
            )

            while hidden_word != word:
                response = await self.bot.wait_for_message(check, timeout=HANGMAN_WAIT)
                message = response
                letter = message.content.lower()

                if letter in word:
                    corrects[letter] = message.author.name
                else:
                    wrongs[letter] = message.author.name
                hidden_word = "".join([x if x in " -" or x in corrects else "_" for x in word])
                if letter in word:
                    await ctx.send(f"@{message.author.name} acertou, a palavra contém {letter.upper()}: {hidden_word}")
                elif len(wrongs) >= 5:
                    return await ctx.send(f"@{message.author.name} errou, a palavra não tem {letter.upper()} e acabaram as tentativas, fim de jogo! a palavra era \"{word}\"")
                else:
                    await ctx.send(f"@{message.author.name} errou, a palavra não tem {letter.upper()}, resta(m) {5 - len(wrongs)} tentativa(s): {hidden_word}")

            users = sorted(Counter(corrects.values()).items(), key=lambda x: x[1], reverse=True)
            users = ", ".join([f"@{user} ({points})" for user, points in users])
            await ctx.send(f'parabéns, a palavra "{word}" foi descoberta! 🏆 {users}')

        except asyncio.TimeoutError:
            await ctx.send(f'acabou o tempo, ninguém descobriu a palavra... era "{word}"')
        except Exception as error:
            logger.exception(error)
            await ctx.send(f'o jogo da forca parou por um erro, a palavra era "{word}"')
        finally:
            self.channels_on_game.remove(ctx.channel.name)

    @helper("jogo da palavra mais comprida com determinada sílaba, dura 30 segundos")
    @cooldown(rate=1, per=15, bucket=Bucket.member)
    @command(aliases=["lw", "maiorpalavra"])
    async def longestword(self, ctx: Context) -> None:
        if ctx.channel.name in self.channels_on_game:
            return await ctx.reply("um jogo já está em andamento nesse canal, aguarde ele finalizar")

        syllable = random_line_from_txt("braybotinho//data//syllables.txt")
        corrects = {}  # {word: user, ...}

        try:
            self.channels_on_game.append(ctx.channel.name)
            await ctx.send(f'@{ctx.author.name} iniciou o jogo, quem enviar a maior palavra com a sílaba "{syllable}" vence, valendo!')
            check = lambda message: (
                message.channel.name == ctx.channel.name
                and " " not in message.content
                and syllable in message.content.lower()
                and message.content.lower() not in corrects
                and corrects.update({message.content.lower(): message.author.name})  # add to dict (and never was True)
            )
            await self.bot.wait_for_message(check, timeout=30)
        except Exception:
            await ctx.send("fim de jogo, calculando o resultado...")
            corrects = sorted(corrects.items(), key=lambda x: len(x[0]), reverse=True)
            try:
                for word, user in corrects:
                    if await self.dicio_api.exists(query=word):
                        return await ctx.send(f'@{user} venceu com a palavra "{word}" 🏆')
            except LookupError:
                return await ctx.send("não consegui conferir as palavras no dicionário agora, o jogo ficou sem resultado 😕")
            await ctx.send("sem vencedores, ninguém respondeu corretamente...")
        finally:
            self.channels_on_game.remove(ctx.channel.name)

    async def valid_words(self, words: dict[str, str]) -> dict[str, str]:
        """Só as palavras que existem, conferindo até 5 por vez no dicionário."""
        limit = asyncio.Semaphore(5)

        async def check(word: str) -> bool:
            async with limit:
                return await self.dicio_api.exists(query=word)

        results = await asyncio.gather(*(check(word) for word in words))
        return {word: user for (word, user), ok in zip(words.items(), results) if ok}

    @helper("jogo de mais palavras com determinada sílaba, dura 30 segundos")
    @cooldown(rate=1, per=15, bucket=Bucket.member)
    @command(aliases=["mw", "maispalavras"])
    async def mostword(self, ctx: Context) -> None:
        if ctx.channel.name in self.channels_on_game:
            return await ctx.reply("um jogo já está em andamento nesse canal, aguarde ele finalizar")

        syllable = random_line_from_txt("braybotinho//data//syllables.txt")
        corrects = {}  # {word: user, ...}

        try:
            self.channels_on_game.append(ctx.channel.name)
            await ctx.send(f'@{ctx.author.name} iniciou o jogo, quem enviar mais palavras (uma por mensagem) com a sílaba "{syllable}" vence, valendo!')
            check = lambda message: (
                message.channel.name == ctx.channel.name
                and " " not in message.content
                and syllable in message.content.lower()
                and message.content.lower() not in corrects
                and corrects.update({message.content.lower(): message.author.name})  # add to dict (and never was True)
            )
            await self.bot.wait_for_message(check, timeout=30)
        except Exception:
            await ctx.send("fim de jogo, calculando o resultado...")
            try:
                corrects = await self.valid_words(corrects)
            except LookupError:
                return await ctx.send("não consegui conferir as palavras no dicionário agora, o jogo ficou sem resultado 😕")
            if corrects:
                corrects = sorted(Counter(corrects.values()).items(), key=lambda x: x[1], reverse=True)
                user = corrects[0][0]
                words = corrects[0][1]
                await ctx.send(f"@{user} venceu com {words} palavras 🏆")
            else:
                await ctx.send("sem vencedores, ninguém respondeu corretamente...")
        finally:
            self.channels_on_game.remove(ctx.channel.name)

    # @helper("jogo de completar a letra da música, ganha quem fizer 5 acertos")
    # @cooldown(rate=1, per=15, bucket=Bucket.member)
    # @command(aliases=["gtl"])
    # async def guessthelyrics(self, ctx: Context, playlist: str = "") -> None:
    #     if ctx.channel.name in self.channels_on_game:
    #         return await ctx.reply("um jogo já está em andamento nesse canal, aguarde ele finalizar")

    #     if "playlist/" in playlist:
    #         init = content.find("playlist/") + len("playlist/")
    #         playlist_id = content[init:]
    #         end = playlist_id.find("?")
    #         if end != -1:
    #             playlist_id = playlist_id[:end]
    #     else:
    #         playlist_id = "37i9dQZEVXbMXbN3EUUhlg"  # Top 50 - Brazil (by Spotify)

    #     no_response = 0
    #     corrects = {}  # {user: points, ...}

    #     try:
    #         self.channels_on_game.append(ctx.channel.name)
    #         await ctx.send(f"@{ctx.author.name} iniciou o jogo, quem acertar a letra de 3 músicas primeiro vence, valendo!")
    #         songs = self.spotify_api.get_songs_from_playlist(url=playlist_id)
    #         songs = random_sort(songs)

    #         for song in songs:
    #             name = song["track_name"]
    #             artist = song["artist_name"]
    #             url = song["track_url"]

    #             try:
    #                 lyrics = await self.genius_api.get_lyrics(title=name, artist=artist)
    #             except Exception as e:
    #                 logger.warning(e)
    #                 continue
    #             if not lyrics:
    #                 continue

    #             if "chorus" in lyrics.lower():
    #                 i = lyrics.lower().index("chorus")
    #                 lines = lyrics[i + len("chorus"):].split("\n")[1:]
    #             elif "refrão" in lyrics.lower():
    #                 i = lyrics.lower().index("refrão")
    #                 lines = lyrics[i + len("refrão"):].split("\n")[1:]
    #             else:
    #                 lines = lyrics.split("\n")
    #                 i = random_number(max=len(lines) // 2)
    #                 lines = lines[i:]

    #             quote = ""
    #             for line in lines:
    #                 quote += f"{line} "
    #                 if len(quote) >= 60:
    #                     break
    #             if "[" in quote and "]" in quote:
    #                 quote = quote[:quote.find("[")] + quote[quote.find("]"):]
    #                 quote = quote.replace("  ", " ")
    #             quote = quote.strip()
    #             if not quote:
    #                 continue

    #             word = random_choice([word for word in quote.split(" ") if len(word) > 4 and word.isalpha()])
    #             hidden_quote = quote.replace(word, "_" * len(word), 1)

    #             try:
    #                 await ctx.send(f'Complete a letra: "{hidden_quote}"')
    #                 check = lambda message: (
    #                     message.channel.name == ctx.channel.name
    #                     and message.content.lower() == word.lower()
    #                 )
    #                 response = await self.bot.wait_for_message(check, timeout=20)
    #                 message = response
    #                 await ctx.send(f"@{message.author.name} acertou, é a música {name} de {artist}, escute em: {url}")
    #                 if message.author.name in corrects:
    #                     corrects[message.author.name] += 1
    #                 else:
    #                     corrects[message.author.name] = 1
    #                 if max(corrects.values()) >= 3:
    #                     break
    #                 no_response = 0
    #             except Exception:
    #                 no_response += 1
    #                 if no_response >= 3:
    #                     break
    #                 await ctx.send("ninguém descobriu a letra, vamos tentar outra...")
    #         else:
    #             await ctx.send("acabaram as músicas da playlist...")

    #         if corrects:
    #             corrects = {user: points for user, points in sorted(corrects.items(), key=lambda x: x[1])}
    #             user = list(corrects.keys())[0]
    #             await ctx.send(f"fim de jogo, @{user} venceu 🏆")
    #         else:
    #             await ctx.send("fim de jogo, sem vencedores, ninguém acertou nada...")
    #     except Exception as e:
    #         raise Exception(e)
    #     finally:
    #         self.channels_on_game.remove(ctx.channel.name)


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Game(bot))
