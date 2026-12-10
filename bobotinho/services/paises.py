# -*- coding: utf-8 -*-
"""Países pela API do IBGE (servicodados.ibge.gov.br), já em português e sem chave."""
import re
import unicodedata
from typing import Optional

from aiohttp import ClientSession

__all__ = ("Paises", "flag")

# como as pessoas chamam -> nome do IBGE (sem acento, minúsculo)
ALIASES = {
    "eua": "estados unidos da america", "usa": "estados unidos da america", "estados unidos": "estados unidos da america",
    "inglaterra": "reino unido", "uk": "reino unido", "escocia": "reino unido", "gra bretanha": "reino unido",
    "holanda": "paises baixos", "russia": "russia federacao russa", "tchequia": "republica tcheca",
    "coreia": "republica da coreia", "coreia do sul": "republica da coreia",
    "coreia do norte": "republica popular democratica da coreia",
}


def simplify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^a-z0-9,]", " ", text).split())


def flag(code: str) -> str:
    """"JP" -> 🇯🇵"""
    return "".join(chr(0x1F1E6 + ord(letter) - ord("A")) for letter in code.upper()) if len(code) == 2 else ""


class Paises:
    BASE = "https://servicodados.ibge.gov.br/api/v1"

    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)
        self.names: dict[str, str] = {}  # nome simplificado -> código ISO de 2 letras

    async def close(self) -> None:
        await self.session.close()

    async def find_code(self, query: str) -> Optional[str]:
        if not self.names:
            async with self.session.get(f"{self.BASE}/localidades/paises") as response:
                for country in await response.json(content_type=None):
                    self.names[simplify(country["nome"])] = country["id"]["ISO-ALPHA-2"]
        query = simplify(query)
        query = ALIASES.get(query, query)
        if query in self.names:
            return self.names[query]
        if len(query) == 2 and query.upper() in self.names.values():
            return query.upper()
        starts = [code for name, code in self.names.items() if name.startswith(query)]
        if starts:
            return starts[0]
        contains = [code for name, code in self.names.items() if query in name]
        return contains[0] if len(contains) == 1 else None

    async def country(self, code: str) -> Optional[dict]:
        async with self.session.get(f"{self.BASE}/paises/{code}") as response:
            data = await response.json(content_type=None)
        return data[0] if data else None

    async def population(self, code: str) -> Optional[tuple[str, int]]:
        """(ano, habitantes) mais recente que o IBGE tem."""
        async with self.session.get(f"{self.BASE}/paises/{code}/indicadores/77849") as response:
            data = await response.json(content_type=None)
        try:
            series = data[0]["series"][0]["serie"]
        except (IndexError, KeyError):
            return None
        values = [(year, value) for item in series for year, value in item.items() if value and year.isdigit()]
        if not values:
            return None
        year, value = max(values)
        return year, int(float(value))
