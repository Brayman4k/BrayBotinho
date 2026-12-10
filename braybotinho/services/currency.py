# -*- coding: utf-8 -*-
"""Cotação de moedas pela AwesomeAPI (economia.awesomeapi.com.br): gratuita e sem chave.

Substituiu a CoinAPI, cujo plano gratuito ficou muito limitado (o código antigo está em
legado/coinapi/). Aceita moedas comuns (USD, EUR, GBP, JPY...) e criptomoedas (BTC, ETH...).
"""
from string import ascii_uppercase

from aiohttp import ClientSession

__all__ = ("Currency",)


class Currency:
    def __init__(self, *, key: str = "", session: ClientSession = None) -> None:
        self.key = key  # não é usada; mantida para não mudar quem cria a classe
        self.session = session or ClientSession(raise_for_status=False)

    async def close(self) -> None:
        await self.session.close()

    async def rate(self, *, base: str, quote: str) -> float:
        base = base.upper()
        quote = quote.upper()
        if not (3 <= len(base) <= 5 and all(x in ascii_uppercase for x in base)):
            raise ValueError(f"Invalid base '{base}'")
        if not (len(quote) == 3 and all(x in ascii_uppercase for x in quote)):
            raise ValueError(f"Invalid quote '{quote}'")
        async with self.session.get(f"https://economia.awesomeapi.com.br/json/last/{base}-{quote}") as response:
            data = await response.json(content_type=None)
        if response.status != 200 or f"{base}{quote}" not in data:
            raise ValueError(f"Unknown pair '{base}-{quote}'")
        return float(data[f"{base}{quote}"]["bid"])
