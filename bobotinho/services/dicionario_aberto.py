# -*- coding: utf-8 -*-
"""Significados pelo Dicionário Aberto (dicionario-aberto.net), gratuito e sem chave.
A base é um dicionário de português antigo (1913), então algumas palavras e grafias são de Portugal."""
import re
import xml.etree.ElementTree as ElementTree
from typing import Optional
from urllib.parse import quote

from aiohttp import ClientSession

__all__ = ("DicionarioAberto",)


def clean(text: str) -> str:
    """Tira a marcação do dicionário: _exemplo_ -> exemplo, Mangueira^2 -> Mangueira."""
    text = re.sub(r"\^\d+", "", text)
    return " ".join(text.replace("_", "").split())


class DicionarioAberto:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    async def define(self, word: str, limit: int = 3) -> Optional[dict]:
        """{"word", "class", "meanings"} da palavra (None se não existir)."""
        word = word.strip().lower()
        if not word:
            return None
        async with self.session.get(f"https://api.dicionario-aberto.net/word/{quote(word)}") as response:
            entries = await response.json(content_type=None)
        if not entries:
            return None
        meanings, word_class, title = [], "", word
        for entry in entries:
            try:
                root = ElementTree.fromstring(entry["xml"])
            except ElementTree.ParseError:
                continue
            title = clean(root.findtext("form/orth") or title)
            for sense in root.findall("sense"):
                word_class = word_class or clean(sense.findtext("gramGrp") or "")
                for line in (sense.findtext("def") or "").splitlines():
                    line = clean(line)
                    if line and line not in meanings:
                        meanings.append(line)
                if len(meanings) >= limit:
                    break
            if len(meanings) >= limit:
                break
        if not meanings:
            return None
        return {"word": title, "class": word_class, "meanings": meanings[:limit]}
