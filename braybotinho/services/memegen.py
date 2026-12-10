# -*- coding: utf-8 -*-
"""Memes pelo Memegen (memegen.link): gratuito, sem chave. A imagem é gerada pela própria URL."""
import time
from urllib.parse import quote

from aiohttp import ClientSession

__all__ = ("Memegen", "POPULAR")

# apelidos em português -> modelo do Memegen
ALIASES = {
    "namorado": "db", "distraido": "db", "distraído": "db", "olhando": "db",
    "tudobem": "fine", "isthisfine": "fine", "cachorro": "fine", "fogo": "fine",
    "pombo": "pigeon", "borboleta": "pigeon", "bobesponja": "spongebob", "esponja": "spongebob", "mocking": "spongebob",
    "gato": "woman-cat", "mulhergato": "woman-cat", "mulher": "woman-cat",
    "botoes": "ds", "botões": "ds", "doisbotoes": "ds", "suor": "ds",
    "cerebro": "gb", "cérebro": "gb", "galaxia": "gb", "galáxia": "gb",
    "plano": "gru", "astronauta": "astronaut", "sempre": "astronaut", "saida": "exit", "saída": "exit",
    "mude": "cmm", "mudeminhaopiniao": "cmm", "pooh": "pooh", "ursinho": "pooh", "harold": "harold", "dor": "harold",
    "sucesso": "success", "kid": "success", "medo": "afraid", "toy": "buzz", "toystory": "buzz", "todolugar": "buzz",
    "drake": "drake", "doge": "doge", "stonks": "stonks", "kermit": "kermit", "sapo": "kermit", "wonka": "wonka",
}
POPULAR = ["drake", "db", "fine", "pigeon", "spongebob", "woman-cat", "ds", "gb", "gru", "stonks", "cmm", "buzz"]
# trocas que o Memegen pede para caracteres especiais no texto
ESCAPES = [("_", "__"), ("-", "--"), (" ", "_"), ("?", "~q"), ("&", "~a"), ("%", "~p"), ("#", "~h"), ("/", "~s"),
           ("\\", "~b"), ("<", "~l"), (">", "~g"), ('"', "''")]


def escape(text: str) -> str:
    text = text.strip()
    if not text:
        return "_"
    for old, new in ESCAPES:
        text = text.replace(old, new)
    return quote(text, safe="~_-'")  # acentos viram %C3%B3, para o link funcionar no chat


class Memegen:
    CACHE_SECONDS = 24 * 3600

    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)
        self.templates: dict[str, int] = {}  # id -> quantas linhas de texto
        self.loaded_at = 0.0

    async def close(self) -> None:
        await self.session.close()

    async def template(self, name: str) -> tuple[str, int] | None:
        """(id, linhas) do modelo pelo id do Memegen ou por um apelido."""
        if not self.templates or time.monotonic() - self.loaded_at > self.CACHE_SECONDS:
            async with self.session.get("https://api.memegen.link/templates/") as response:
                self.templates = {item["id"]: item.get("lines", 2) for item in await response.json()}
            self.loaded_at = time.monotonic()
        name = name.strip().lower()
        name = ALIASES.get(name, name)
        return (name, self.templates[name]) if name in self.templates else None

    @staticmethod
    def url(template: str, lines: list[str]) -> str:
        return f"https://api.memegen.link/images/{template}/{'/'.join(escape(line) for line in lines)}.png"
