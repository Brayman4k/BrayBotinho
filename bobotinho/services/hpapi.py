# -*- coding: utf-8 -*-
"""Personagens de Harry Potter pela HP-API (hp-api.onrender.com), gratuita e sem chave."""
import re
import unicodedata
from typing import Optional

from aiohttp import ClientSession

__all__ = ("HPAPI", "HOUSES", "describe_character", "simplify")

# casa: (nome em português, emoji)
HOUSES = {
    "Gryffindor": ("Grifinória", "🦁"),
    "Slytherin": ("Sonserina", "🐍"),
    "Ravenclaw": ("Corvinal", "🦅"),
    "Hufflepuff": ("Lufa-Lufa", "🦡"),
}
SPECIES = {
    "ghost": "fantasma", "goblin": "duende", "owl": "coruja", "centaur": "centauro", "house-elf": "elfo doméstico",
    "giant": "gigante", "half-giant": "meio-gigante", "werewolf": "lobisomem", "cat": "gato", "dog": "cachorro",
    "acromantula": "acromântula", "snake": "cobra", "phoenix": "fênix", "toad": "sapo", "poltergeist": "poltergeist",
    "three-headed dog": "cão de três cabeças", "dragon": "dragão", "cephalopod": "cefalópode", "selkie": "selkie",
    "serpent": "serpente", "hippogriff": "hipogrifo", "hat": "chapéu", "pygmy puff": "mini-pufe", "vampire": "vampiro",
    "half-human": "meio-humano",
}
# (masculino, feminino)
ANCESTRY = {
    "pure-blood": ("sangue-puro", "sangue-puro"), "half-blood": ("mestiço", "mestiça"),
    "muggleborn": ("nascido trouxa", "nascida trouxa"), "muggle": ("trouxa", "trouxa"), "squib": ("aborto", "aborto"),
    "half-veela": ("meio-veela", "meio-veela"), "quarter-veela": ("um quarto veela", "um quarto veela"),
}
PATRONUS = {
    "stag": "cervo", "hare": "lebre", "otter": "lontra", "Jack Russell terrier": "Jack Russell terrier",
    "tabby cat": "gato malhado", "swan": "cisne", "doe": "corça", "Non-Corporeal": "não corpóreo", "horse": "cavalo",
    "wolf": "lobo", "weasel": "doninha", "lynx": "lince", "persian cat": "gato persa", "Phoenix": "fênix",
    "boar": "javali", "goat": "bode",
}
WOOD = {
    "cherry": "cerejeira", "willow": "salgueiro", "yew": "teixo", "hornbeam": "carpino", "holly": "azevinho",
    "vine": "videira", "hawthorn": "espinheiro", "fir": "abeto", "ash": "freixo", "oak": "carvalho",
    "cypress": "cipreste", "walnut": "nogueira", "cedar": "cedro", "birch": "bétula", "elm": "olmo",
    "mahogany": "mogno", "alder": "amieiro", "larch": "lariço", "hazel": "aveleira", "chestnut": "castanheira",
}
CORE = {
    "dragon heartstring": "fibra de coração de dragão", "unicorn tail hair": "pelo de cauda de unicórnio",
    "unicorn hair": "pelo de unicórnio", "phoenix tail feather": "pena de cauda de fênix", "phoenix feather": "pena de fênix",
}


# nomes da tradução brasileira -> nome na API
BRAZILIAN_NAMES = {
    "edwiges": "hedwig", "bichento": "crookshanks", "perebas": "scabbers", "fofo": "fluffy", "canino": "fang",
    "bicuco": "buckbeak", "monstro": "kreacher", "pirraca": "peeves", "murta que geme": "moaning myrtle",
    "olho tonto": "alastor moody", "almofadinhas": "sirius black", "aluado": "remus lupin", "rabicho": "peter pettigrew",
    "pontas": "james potter", "neville": "neville longbottom", "minerva": "minerva mcgonagall",
}


def simplify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9 ]", "", text).strip()


def describe_character(char: dict) -> str:
    female = char.get("gender") == "female"
    parts = [char["name"]]
    details = []
    if char.get("house") in HOUSES:
        name, emoji = HOUSES[char["house"]]
        details.append(f"{name} {emoji}")
    if char.get("species") and char["species"] != "human":
        details.append(SPECIES.get(char["species"], char["species"]))
    if char.get("ancestry") in ANCESTRY:
        details.append(ANCESTRY[char["ancestry"]][female])
    if char.get("patronus"):
        details.append(f"patrono: {PATRONUS.get(char['patronus'], char['patronus'])}")
    wand = char.get("wand") or {}
    if wand.get("wood") or wand.get("core"):
        bits = [WOOD.get(wand.get("wood"), wand.get("wood")), CORE.get(wand.get("core"), wand.get("core"))]
        if wand.get("length"):
            bits.append(f"{wand['length']:g} polegadas".replace(".", ","))
        details.append("varinha: " + ", ".join(bit for bit in bits if bit))
    if char.get("actor"):
        details.append(f"{'atriz' if female else 'ator'}: {char['actor']}")
    if char.get("alive") is False:
        details.append("morta 🪦" if female else "morto 🪦")
    return parts[0] + (": " + " | ".join(details) if details else "")


class HPAPI:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)
        self.characters: list[dict] = []

    async def close(self) -> None:
        await self.session.close()

    async def load(self) -> list[dict]:
        if not self.characters:  # a lista não muda: baixa uma vez só
            async with self.session.get("https://hp-api.onrender.com/api/characters") as response:
                self.characters = await response.json(content_type=None)
        return self.characters

    async def find(self, query: str) -> Optional[dict]:
        """Personagem pelo nome (ou apelido): exato, depois começando com, depois contendo."""
        query = simplify(query)
        query = BRAZILIAN_NAMES.get(query, query)
        if not query:
            return None
        characters = await self.load()
        names = lambda char: [simplify(char["name"]), *(simplify(alt) for alt in char.get("alternate_names", []))]
        for match in (
            lambda name: name == query,
            lambda name: name.startswith(query),
            lambda name: any(word == query for word in name.split()),
            lambda name: query in name,
        ):
            found = [char for char in characters if any(match(name) for name in names(char))]
            if found:
                # o mais completo primeiro (quem tem casa, ator etc.)
                return max(found, key=lambda char: sum(bool(char.get(k)) for k in ("house", "actor", "patronus", "image")))
        return None
