# -*- coding: utf-8 -*-
"""Nomes do Censo 2010 pela API do IBGE (servicodados.ibge.gov.br), gratuita e sem chave."""
import asyncio
import re
import unicodedata
from typing import Optional

from aiohttp import ClientSession

__all__ = ("IBGE", "DECADES", "decade_label", "plain")

DECADES = (1930, 1940, 1950, 1960, 1970, 1980, 1990, 2000)

# o IBGE devolve os nomes sem acento: os mais comuns dos rankings voltam com acento
ACCENTS = {
    name.lower().translate(str.maketrans("áâãéêíóôõúç", "aaaeeiooouc")): name
    for name in (
        "José", "João", "Antônio", "Sebastião", "Patrícia", "Márcia", "Lúcia", "Cláudia", "Cláudio", "Sérgio",
        "Fábio", "Márcio", "Vinícius", "Júlia", "Vitória", "Letícia", "Cecília", "Mônica", "Vânia", "Sônia",
        "Rosângela", "Luíza", "Luís", "Raimundo", "Benedito", "Conceição", "Aparecida", "Tânia", "Flávia", "Flávio",
        "Rogério", "Valéria", "Bárbara", "Inês", "Joaquim", "Antônia", "Gonçalo", "Simão", "Estêvão", "Thaís",
        "Lívia", "Otávio", "Caíque", "Cauã", "Kauã", "Isaías", "Elias", "Matheus", "Ângela", "Débora", "Jéssica",
        "Vítor", "Natália", "Júnior", "Lúcio", "Mário", "Aurélio", "Glória", "Tereza", "Graça", "Emília", "Amélia",
    )
}


def pretty(name: str) -> str:
    """"JOAO" -> "João"; nomes que não estão na lista ficam só com a inicial maiúscula."""
    return ACCENTS.get(name.lower(), name.title())


def decade_label(period: str) -> str:
    """"[1990,2000[" -> "anos 90"; "1930[" -> "antes de 1930"."""
    numbers = re.findall(r"\d{4}", period)
    if period.startswith("[") and numbers:
        start = int(numbers[0])
        return "anos 2000" if start == 2000 else f"anos {str(start)[2:]}"
    return f"antes de {numbers[0]}" if numbers else period


def plain(name: str) -> str:
    """A API só aceita nomes sem acento: "João" -> "joao"."""
    name = unicodedata.normalize("NFKD", name.strip().lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", name)


class IBGE:
    URL = "https://servicodados.ibge.gov.br/api/v2/censos/nomes"

    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    async def get(self, path: str, **params) -> list:
        async with self.session.get(f"{self.URL}/{path}", params=params) as response:
            return await response.json(content_type=None)

    async def name(self, name: str) -> Optional[dict]:
        """Total de pessoas com o nome, década em que ele mais apareceu e quantos são homens e mulheres."""
        query = plain(name)
        if not query:
            return None
        total, men, women = await asyncio.gather(self.get(query), self.get(query, sexo="M"), self.get(query, sexo="F"))
        if not total:
            return None
        decades = total[0]["res"]
        peak = max(decades, key=lambda item: item["frequencia"])
        count = lambda data: sum(item["frequencia"] for item in data[0]["res"]) if data else 0
        return {
            "name": pretty(total[0]["nome"]),
            "total": sum(item["frequencia"] for item in decades),
            "peak": decade_label(peak["periodo"]),
            "peak_count": peak["frequencia"],
            "men": count(men),
            "women": count(women),
        }

    async def ranking(self, decade: int = None, sex: str = None) -> list[tuple[str, int]]:
        """Nomes mais comuns (no geral ou da década), opcionalmente só de um sexo ("m" ou "f")."""
        params = {}
        if decade:
            params["decada"] = decade
        if sex:
            params["sexo"] = sex
        data = await self.get("ranking", **params)
        return [(pretty(item["nome"]), item["frequencia"]) for item in data[0]["res"]] if data else []
