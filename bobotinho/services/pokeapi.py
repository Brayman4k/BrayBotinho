# -*- coding: utf-8 -*-
"""Pokémon pela PokéAPI (pokeapi.co), gratuita e sem chave."""
import random
import re
import unicodedata
from typing import Optional

from aiohttp import ClientResponseError, ClientSession

__all__ = ("PokeAPI", "TOTAL_POKEMON", "normalize_name")

TOTAL_POKEMON = 1025  # da 1ª à 9ª geração

TYPES = {
    "normal": "normal", "fire": "fogo", "water": "água", "grass": "planta", "electric": "elétrico",
    "ice": "gelo", "fighting": "lutador", "poison": "venenoso", "ground": "terrestre", "flying": "voador",
    "psychic": "psíquico", "bug": "inseto", "rock": "pedra", "ghost": "fantasma", "dragon": "dragão",
    "dark": "sombrio", "steel": "aço", "fairy": "fada", "stellar": "estelar",
}
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9}


def normalize_name(name: str) -> str:
    """"Mr. Mime", "mr mime" e "MR-MIME" viram "mrmime" (para comparar respostas)."""
    name = unicodedata.normalize("NFKD", name.lower())
    name = name.replace("♀", "f").replace("♂", "m")
    return re.sub(r"[^a-z0-9]", "", name.encode("ascii", "ignore").decode())


def api_slug(query: str) -> str:
    """Nome digitado no chat -> nome na URL da PokéAPI ("Mr. Mime" -> "mr-mime")."""
    query = query.strip().lower().replace("♀", "-f").replace("♂", "-m").replace("’", "'")
    query = unicodedata.normalize("NFKD", query).encode("ascii", "ignore").decode().replace(".", "").replace("'", "")
    return re.sub(r"[\s_]+", "-", query).lstrip("#").lstrip("0") or "0"


class PokeAPI:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    async def get(self, path: str) -> Optional[dict]:
        try:
            async with self.session.get(f"https://pokeapi.co/api/v2/{path}") as response:
                return await response.json()
        except ClientResponseError as error:
            if error.status == 404:
                return None
            raise

    async def info(self, query: str = "") -> Optional[dict]:
        """Dados de um Pokémon pelo nome ou número (vazio: um aleatório). None se não existir."""
        slug = api_slug(query) if query else str(random.randint(1, TOTAL_POKEMON))
        species = await self.get(f"pokemon-species/{slug}")
        if not species:
            return None
        number = species["id"]
        pokemon = await self.get(f"pokemon/{number}")
        name = next((n["name"] for n in species["names"] if n["language"]["name"] == "en"), species["name"].title())
        generation = ROMAN.get(species["generation"]["name"].rsplit("-", 1)[-1], 0)
        return {
            "id": number,
            "name": name,
            "types": [TYPES.get(t["type"]["name"], t["type"]["name"]) for t in pokemon["types"]],
            "height": pokemon["height"] / 10,  # decímetros -> metros
            "weight": pokemon["weight"] / 10,  # hectogramas -> quilos
            "generation": generation,
            "legendary": species["is_legendary"],
            "mythical": species["is_mythical"],
            "image": f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/{number}.png",
        }
