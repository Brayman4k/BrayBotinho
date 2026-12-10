# -*- coding: utf-8 -*-
import html
import re

from aiohttp import ClientSession, ClientTimeout

from braybotinho.ext.logger import logger
from braybotinho.services.dicionario_aberto import DicionarioAberto

__all__ = ("Dicio",)


class Utils:

    @staticmethod
    def remove_tags(html: str) -> str:
        new_text = ""
        tag = False
        for char in html:
            if not tag and char == "<":
                tag = True
            elif not tag:
                new_text += char
            elif tag and char == ">":
                tag = False
        return new_text

    @staticmethod
    def text_between(text: str, before: str, after: str) -> str:
        start = text.find(before)
        if start > -1:
            start += len(before)
        if before[-1] != ">":
            start = text.find(">", start) + 1
        end = text.find(after, start)
        if after[0] != "<":
            end = text.find("<", start)
        if -1 < start < end:
            return text[start:end]
        return ""

    @staticmethod
    def remove_spaces(text: str) -> str:
        text = text.replace("\t", " ")
        text = text.replace("\n", " ")
        text = text.replace("\r", " ")
        while text.find("  ") > -1:
            text = text.replace("  ", " ")
        return text.strip()

    @staticmethod
    def remove_accents(text: str) -> str:
        reference = [('a', 'áàâãä'), ('e', 'éèêë'), ('i', 'íìîï'), ('o', 'óòôõö'), ('u', 'úùûü'), ('c', 'ç')]
        new_text = ""
        for char in text:
            for clear_vowal, possible_accents in reference:
                if char in possible_accents:
                    new_text += clear_vowal
                    break
            else:
                new_text += char
        return new_text

    @staticmethod
    def split_html_tag(text: str, tag: str) -> str:
        return list(filter(None, re.split(f'<[^>]*{tag}[^>]*>', text)))


class Word:

    def __init__(self, page: str) -> None:
        self.page = page
        self.label = Utils.remove_spaces(Utils.remove_tags(Utils.text_between(self.page, "<h1", "</h1>")))

    def __str__(self) -> str:
        return self.label

    def __bool__(self) -> bool:
        return self.label != "Não encontrada"

    def _section(self) -> str:
        return Utils.text_between(self.page, 'class="significado', '</p>')

    def meaning(self) -> str:
        etymology, word_class = self.etymology(), self.word_class()
        meaning = Utils.split_html_tag(self._section(), 'span')
        meaning = [Utils.remove_spaces(Utils.remove_tags(x)) for x in meaning]
        meaning = " ".join([x for x in meaning if x and x != etymology])
        if word_class:
            meaning = meaning.replace(word_class, "")
        if etymology:
            meaning = meaning.replace(etymology, "")
        return Utils.remove_spaces(meaning)

    def etymology(self) -> str:
        etymology = Utils.text_between(self._section(), 'class="etim', '</span>')
        return Utils.remove_spaces(Utils.remove_tags(etymology))

    def word_class(self) -> str:
        word_class = Utils.text_between(self._section(), 'class="cl', '</span>')
        return Utils.remove_spaces(Utils.remove_tags(word_class))

    def synonyms(self) -> str:
        synonyms = []
        page = self.page
        if page.find('class="adicional sinonimos"') > -1:
            html = Utils.text_between(page, 'class="adicional sinonimos"', '</p>')
            while html.find('<a') > -1:
                synonym = Utils.text_between(html, '<a', '</a>')
                synonym = Utils.remove_spaces(synonym).strip().lower()
                synonyms.append(synonym)
                html = html.replace('<a', "", 1).replace('</a>', "", 1)
        return ", ".join(synonyms)


class Dicio:
    """Confere se uma palavra existe no Dicio (dicio.com.br), que conhece plurais e verbos conjugados.

    O Dicio não tem API: a página é lida como HTML. Se o site mudar ou sair do ar, a conferência
    passa para o Dicionário Aberto (só formas básicas, como "bonito" e "falar"). Se os dois falharem,
    `exists` levanta LookupError para o jogo avisar em vez de dar a vitória a qualquer palavra.
    """

    def __init__(self, *, session: ClientSession = None) -> None:
        self.session = session or ClientSession(
            raise_for_status=False, headers={"User-Agent": "Mozilla/5.0 (BrayBotinho)"}, timeout=ClientTimeout(total=10)
        )
        self.fallback = DicionarioAberto()
        self.cache: dict[str, bool] = {}

    async def close(self) -> None:
        await self.session.close()
        await self.fallback.close()

    async def exists(self, *, query: str) -> bool:
        query = Utils.remove_accents(query.strip()).lower()
        if not query or not re.fullmatch(r"[a-z-]+", query):
            return False
        if query in self.cache:
            return self.cache[query]
        try:
            found = await self._dicio(query)
        except Exception as error:
            logger.warning(f"Dicio indisponível ({error!r}), usando o Dicionário Aberto para '{query}'")
            found = None
        if found is None:
            try:
                found = bool(await self.fallback.define(query, limit=1))
            except Exception as error:
                raise LookupError(f"não deu para conferir a palavra '{query}'") from error
        self.cache[query] = found
        return found

    async def _dicio(self, query: str):
        """True/False quando o Dicio responde do jeito esperado; None quando a resposta é estranha."""
        async with self.session.get(f"https://www.dicio.com.br/{query}/") as response:
            if response.status == 404:
                return False
            if response.status != 200:
                return None
            page = html.unescape(await response.text())
        word = Word(page)
        if not word.label:  # sem o título da palavra: o site mudou ou é uma página de erro
            return None
        return bool(word)
