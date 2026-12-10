# -*- coding: utf-8 -*-
"""Tradução do %t.

1. Google Tradutor não oficial (deep-translator): melhor qualidade, mas o Google às vezes
   bloqueia o IP com uma página de "tráfego incomum" (deep-translator avisa TooManyRequests).
2. Reserva: MyMemory (mymemory.translated.net), gratuito e sem chave, com limite diário
   de caracteres por IP.
"""
import asyncio
import html
import logging
from typing import Optional

from aiohttp import ClientSession
from deep_translator import GoogleTranslator

__all__ = ("Translator",)

logger = logging.getLogger(__name__)


class Translator:
    def __init__(self, *, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=False)

    async def close(self) -> None:
        await self.session.close()

    async def translate(self, *, text: str, source: str = "auto", target: str = "pt") -> Optional[str]:
        try:
            return await asyncio.to_thread(GoogleTranslator(source=source, target=target).translate, text)
        except Exception as error:
            logger.warning(f"Google Tradutor falhou ({type(error).__name__}), usando o MyMemory")
        return await self.translate_mymemory(text=text, source=source, target=target)

    async def translate_mymemory(self, *, text: str, source: str = "auto", target: str = "pt") -> Optional[str]:
        source = "autodetect" if source == "auto" else source
        target = "pt-BR" if target == "pt" else target
        async with self.session.get(
            "https://api.mymemory.translated.net/get",
            params={"q": text[:500], "langpair": f"{source}|{target}"},
        ) as response:
            data = await response.json(content_type=None)
        if data.get("responseStatus") != 200 or data.get("quotaFinished"):
            logger.warning(f"MyMemory falhou: {data.get('responseDetails')}")
            return None
        return html.unescape(data["responseData"]["translatedText"])
