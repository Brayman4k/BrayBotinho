# -*- coding: utf-8 -*-
"""Cotação de moedas: AwesomeAPI primeiro, com Coinbase e ExchangeRate-API de reserva (todas sem chave).

Substituiu a CoinAPI, cujo plano gratuito ficou muito limitado (o código antigo está em
legado/coinapi/). Aceita moedas comuns (USD, EUR, GBP, JPY...) e criptomoedas (BTC, ETH...).
A AwesomeAPI passou a limitar o uso sem chave (429): quando ela recusa, o bot pula ela por
10 minutos e usa as reservas. Cada cotação fica guardada 4 horas, para não gastar a cota à toa.
"""
import time
from string import ascii_uppercase

from typing import Optional

from aiohttp import ClientSession, ClientTimeout

__all__ = ("Currency",)

CACHE_SECONDS = 4 * 60 * 60  # o comando é pouco usado: a cotação fica guardada 4 horas
AWESOME_PAUSE = 600  # depois de um 429 da AwesomeAPI, quanto tempo usar só as reservas


class Currency:
    def __init__(self, *, key: str = "", session: ClientSession = None) -> None:
        self.key = key  # não é usada; mantida para não mudar quem cria a classe
        self.session = session or ClientSession(raise_for_status=False)
        self._cache: dict[str, tuple[float, float]] = {}
        self._awesome_off_until = 0.0

    async def close(self) -> None:
        await self.session.close()

    async def rate(self, *, base: str, quote: str) -> float:
        base = base.upper()
        quote = quote.upper()
        if not (3 <= len(base) <= 5 and all(x in ascii_uppercase for x in base)):
            raise ValueError(f"Invalid base '{base}'")
        if not (len(quote) == 3 and all(x in ascii_uppercase for x in quote)):
            raise ValueError(f"Invalid quote '{quote}'")
        pair = f"{base}{quote}"
        cached = self._cache.get(pair)
        if cached and time.monotonic() - cached[1] < CACHE_SECONDS:
            return cached[0]
        sources = [self._awesome, self._coinbase, self._exchangerate]
        if time.monotonic() < self._awesome_off_until:
            sources.pop(0)
        for source in sources:
            try:
                value = await source(base, quote)
            except Exception:
                value = None
            if value:
                self._cache[pair] = (value, time.monotonic())
                return value
        raise ValueError(f"Unknown pair '{base}-{quote}'")

    async def _get(self, url: str) -> tuple[int, dict]:
        async with self.session.get(url, timeout=ClientTimeout(total=10)) as response:
            return response.status, await response.json(content_type=None)

    async def _awesome(self, base: str, quote: str) -> Optional[float]:
        status, data = await self._get(f"https://economia.awesomeapi.com.br/json/last/{base}-{quote}")
        if status == 429:
            self._awesome_off_until = time.monotonic() + AWESOME_PAUSE
            return None
        if status != 200 or f"{base}{quote}" not in data:
            return None
        return float(data[f"{base}{quote}"]["bid"])

    async def _coinbase(self, base: str, quote: str) -> Optional[float]:
        # moedas e criptomoedas; "rates" diz quanto de cada moeda vale 1 unidade da base
        status, data = await self._get(f"https://api.coinbase.com/v2/exchange-rates?currency={base}")
        value = (data.get("data") or {}).get("rates", {}).get(quote) if status == 200 else None
        return float(value) if value else None

    async def _exchangerate(self, base: str, quote: str) -> Optional[float]:
        # só moedas comuns, atualizada uma vez por dia
        status, data = await self._get(f"https://open.er-api.com/v6/latest/{base}")
        value = data.get("rates", {}).get(quote) if status == 200 and data.get("result") == "success" else None
        return float(value) if value else None
