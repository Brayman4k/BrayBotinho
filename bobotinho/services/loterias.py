# -*- coding: utf-8 -*-
"""Resultados das Loterias Caixa pela API pública do portal de loterias (sem chave)."""
from aiohttp import ClientSession

__all__ = ("Loterias", "GAMES")

# apelido -> (código da API, nome bonito)
GAMES = {
    "megasena": ("megasena", "Mega-Sena"), "mega": ("megasena", "Mega-Sena"), "sena": ("megasena", "Mega-Sena"),
    "lotofacil": ("lotofacil", "Lotofácil"), "lotofácil": ("lotofacil", "Lotofácil"),
    "quina": ("quina", "Quina"), "lotomania": ("lotomania", "Lotomania"),
    "duplasena": ("duplasena", "Dupla Sena"), "dupla": ("duplasena", "Dupla Sena"),
    "timemania": ("timemania", "Timemania"), "diadesorte": ("diadesorte", "Dia de Sorte"),
    "maismilionaria": ("maismilionaria", "+Milionária"), "+milionaria": ("maismilionaria", "+Milionária"),
    "milionaria": ("maismilionaria", "+Milionária"), "milionária": ("maismilionaria", "+Milionária"),
}


class Loterias:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True, headers={"User-Agent": "Mozilla/5.0"})

    async def close(self) -> None:
        await self.session.close()

    async def latest(self, game: str) -> dict:
        async with self.session.get(f"https://servicebus2.caixa.gov.br/portaldeloterias/api/{game}") as response:
            return await response.json(content_type=None)
