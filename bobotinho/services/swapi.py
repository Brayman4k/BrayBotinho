# -*- coding: utf-8 -*-
"""Personagens de Star Wars pela SWAPI (swapi.info), gratuita e sem chave."""
import re
import unicodedata
from typing import Optional

from aiohttp import ClientSession

__all__ = ("SWAPI",)

SPECIES = {
    "Human": "humano", "Droid": "droide", "Wookie": "wookiee", "Yoda's species": "da espécie do Yoda",
}
# episódio -> título em português
ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI"}


def simplify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9 ]", "", text.replace("-", " ")).strip()


class SWAPI:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)
        self.data: dict[str, list[dict]] = {}

    async def close(self) -> None:
        await self.session.close()

    async def load(self, resource: str) -> list[dict]:
        if resource not in self.data:  # os dados não mudam: baixa uma vez só
            async with self.session.get(f"https://swapi.info/api/{resource}") as response:
                self.data[resource] = await response.json(content_type=None)
        return self.data[resource]

    async def by_url(self, resource: str, url: str) -> Optional[dict]:
        return next((item for item in await self.load(resource) if item["url"] == url), None)

    async def find(self, query: str) -> Optional[dict]:
        query = simplify(query)
        if not query:
            return None
        people = await self.load("people")
        for match in (
            lambda name: name == query,
            lambda name: name.startswith(query),
            lambda name: query in name.split(),
            lambda name: query in name,
        ):
            found = [person for person in people if match(simplify(person["name"]))]
            if found:
                return found[0]
        return None

    async def describe(self, person: dict) -> str:
        details = []
        species = [await self.by_url("species", url) for url in person.get("species", [])]
        species_name = SPECIES.get(species[0]["name"], species[0]["name"]) if species and species[0] else "humano"
        planet = await self.by_url("planets", person.get("homeworld", ""))
        origin = f" de {planet['name']}" if planet and planet["name"] != "unknown" else ""
        details.append(f"{species_name}{origin}")
        size = []
        if person.get("height", "").isdigit():
            size.append(f"{int(person['height']) / 100:.2f} m".replace(".", ","))
        mass = person.get("mass", "").replace(",", "")
        if mass.replace(".", "", 1).isdigit():
            size.append(f"{float(mass):g} kg".replace(".", ","))
        if size:
            details.append(", ".join(size))
        born = person.get("birth_year", "")
        if born.endswith("BBY"):
            details.append(f"nasceu em {born[:-3].replace('.', ',')} ABY")
        elif born.endswith("ABY"):
            details.append(f"nasceu em {born[:-3].replace('.', ',')} DBY")
        films = [await self.by_url("films", url) for url in person.get("films", [])]
        episodes = sorted(film["episode_id"] for film in films if film)
        if episodes:
            details.append("episódios " + ", ".join(ROMAN[e] for e in episodes))
        return f"{person['name']}: " + " | ".join(details)
