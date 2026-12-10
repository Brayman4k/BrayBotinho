# -*- coding: utf-8 -*-
import re
from braybotinho.bot import BrayBotinho
from braybotinho.ext.commands import Bucket, Cog, Context, cooldown, command, examples, helper, usage
from braybotinho.services.deezer import Deezer
from braybotinho.services.mcstatus import MinecraftStatus
from braybotinho.services.steam import Steam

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


class Extras(Cog):
    """Extras

    Música, Steam e Minecraft
    """

    def __init__(self, bot: BrayBotinho) -> None:
        self.bot = bot
        self.deezer_api = Deezer()
        self.steam_api = Steam()
        self.minecraft_api = MinecraftStatus()

    async def component_teardown(self) -> None:
        await self.deezer_api.close()
        await self.steam_api.close()
        await self.minecraft_api.close()

    @helper("veja as músicas mais tocadas no Brasil agora (Deezer)")
    @cooldown(rate=1, per=30, bucket=Bucket.channel)
    @command(aliases=["topmúsicas", "rankmusicas", "hits", "paradas"])
    async def topmusicas(self, ctx: Context) -> None:
        tracks = await self.deezer_api.chart(limit=5)
        if not tracks:
            return await ctx.reply("não consegui ver as mais tocadas agora")
        entries = " | ".join(
            f"{i}º {track['title']} - {track['artist']['name']}" for i, track in enumerate(tracks, start=1)
        )
        return await ctx.reply(f"mais tocadas no Brasil: {entries} 🎶")

    @helper("procure uma música: artista, álbum, duração e link para ouvir")
    @usage("para usar: %musica <nome da música ou artista>")
    @cooldown(rate=3, per=15, bucket=Bucket.member)
    @command(aliases=["música", "song", "som"])
    async def musica(self, ctx: Context, *, query: str = "") -> None:
        if not query.strip():
            return await ctx.reply(f"para usar: {ctx.prefix}musica <nome da música ou artista>")
        track = await self.deezer_api.search(query.strip())
        if not track:
            return await ctx.reply("não achei essa música")
        minutes, seconds = divmod(int(track.get("duration") or 0), 60)
        album = (track.get("album") or {}).get("title")
        parts = [f"{track['title']} - {track['artist']['name']}"]
        if album and album != track["title"]:
            parts.append(f"álbum: {album}")
        parts.append(f"{minutes}:{seconds:02d}")
        return await ctx.reply(" | ".join(parts) + f" 🎵 https://www.deezer.com/track/{track['id']}")

    @helper("veja o preço de um jogo na Steam, em reais")
    @usage("para usar: %steam <nome do jogo>")
    @cooldown(rate=2, per=10, bucket=Bucket.member)
    @command(aliases=["preco", "preço"])
    async def steam(self, ctx: Context, *, game: str = "") -> None:
        game = game.strip()
        if not game:
            return await ctx.reply(f"para usar: {ctx.prefix}steam <nome do jogo>")
        found = await self.steam_api.search(game)
        if not found:
            return await ctx.reply("não achei esse jogo na Steam")
        price = found["price"]
        link = f"https://store.steampowered.com/app/{found['id']}"
        if not price:
            text = "não está à venda (ou ainda não foi lançado)"
        elif price.get("free"):
            text = "é de graça 🆓"
        elif price.get("discount_percent"):
            text = f"{price['final_formatted']} 🔥 -{price['discount_percent']}% (era {price['initial_formatted']})"
        else:
            text = price["final_formatted"]
        return await ctx.reply(f"🎮 {found['name']}: {text} {link}")

    @helper("veja se um servidor de Minecraft está online e quantos jogadores tem")
    @usage("para usar: %mc <endereço do servidor>, ex: %mc mc.hypixel.net (servidor Bedrock: %mc <endereço> bedrock)")
    @examples(
        ("%mc mc.hypixel.net", "status de um servidor Java"),
        ("%mc play.cubecraft.net bedrock", "status de um servidor Bedrock"),
    )
    @cooldown(rate=2, per=10, bucket=Bucket.member)
    @command(aliases=["minecraft", "servidormc"])
    async def mc(self, ctx: Context, host: str = "", edition: str = "") -> None:
        host = host.strip().lower()
        if not host or not re.fullmatch(r"[a-z0-9.-]+(:\d{1,5})?", host):
            return await ctx.reply(f"para usar: {ctx.prefix}mc <endereço do servidor>, por exemplo {ctx.prefix}mc mc.hypixel.net")
        bedrock = edition.lower() in ("bedrock", "be", "pe")
        data = await self.minecraft_api.status(host, "bedrock" if bedrock else "java")
        if not data.get("online"):
            return await ctx.reply(f"⛏️ {host} está offline (ou não existe)")
        players = data.get("players") or {}
        version = ((data.get("version") or {}).get("name_clean") or (data.get("version") or {}).get("name") or "").strip()
        motd = " ".join(((data.get("motd") or {}).get("clean") or "").split())
        parts = [f"⛏️ {host} está online: {players.get('online', 0)}/{players.get('max', 0)} jogadores"]
        if version:
            parts.append(f"versão {shorten(version, 40)}")
        if motd:
            parts.append(shorten(motd, 120))
        return await ctx.reply(" | ".join(parts))


async def setup(bot: BrayBotinho) -> None:
    await bot.add_component(Extras(bot))
