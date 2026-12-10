# -*- coding: utf-8 -*-
"""Idiomas do %t: nomes em português (com ou sem acento) e siglas aceitas pelo Google Tradutor."""
import unicodedata
from typing import Optional

__all__ = ("LANGUAGES", "language_code", "languages_list")

# sigla -> nome; a ordem é a da lista mostrada no %t idiomas
LANGUAGES = {
    "pt": "português", "en": "inglês", "es": "espanhol", "fr": "francês", "de": "alemão", "it": "italiano",
    "ja": "japonês", "ko": "coreano", "zh-CN": "chinês", "ru": "russo", "ar": "árabe", "nl": "holandês",
    "pl": "polonês", "tr": "turco", "uk": "ucraniano", "el": "grego", "sv": "sueco", "hi": "hindi",
    "iw": "hebraico", "la": "latim", "ca": "catalão", "eo": "esperanto", "id": "indonésio", "th": "tailandês",
    "vi": "vietnamita", "fi": "finlandês", "da": "dinamarquês", "no": "norueguês", "cs": "tcheco", "ro": "romeno",
    "hu": "húngaro", "gl": "galego", "eu": "basco", "tl": "filipino",
}
# outros jeitos de escrever
EXTRA = {
    "zh": "zh-CN", "cn": "zh-CN", "mandarim": "zh-CN", "he": "iw", "japones": "ja", "ingles": "en", "br": "pt",
    "portugues": "pt", "chines": "zh-CN", "frances": "fr", "alemao": "de", "arabe": "ar", "holandes": "nl",
    "polones": "pl", "grego": "el", "hebraico": "iw", "catalao": "ca", "indonesio": "id", "tailandes": "th",
    "finlandes": "fi", "dinamarques": "da", "noruegues": "no", "tcheco": "cs", "checo": "cs", "hungaro": "hu",
    "tagalo": "tl", "neerlandes": "nl", "persa": "fa", "fa": "fa", "auto": "auto",
}


def plain(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")


_BY_NAME = {plain(name): code for code, name in LANGUAGES.items()}
_BY_CODE = {code.lower(): code for code in LANGUAGES}


def language_code(text: str) -> Optional[str]:
    """"inglês", "ingles", "EN" ou "en" -> "en"; desconhecido -> None."""
    key = plain(text.strip())
    return _BY_CODE.get(key) or _BY_NAME.get(key) or EXTRA.get(key)


def languages_list(limit: int = 24) -> str:
    """Os mais usados, para caber numa mensagem do chat (os outros também funcionam)."""
    shown = list(LANGUAGES.items())[:limit]
    return ", ".join(f"{name} ({code.split('-')[0]})" for code, name in shown) + " e outros"
