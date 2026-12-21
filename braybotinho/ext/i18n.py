# -*- coding: utf-8 -*-
"""Línguas do bot, escolhidas por canal (%idioma ou o painel do site).

O texto em português fica no código e é a própria chave da tradução:

    tr("você rolou {total} 🎲", total=total)

O catálogo de cada língua é um JSON em `braybotinho/data/<língua>/textos.json` ({"português": "tradução"}). Texto sem
tradução sai em português. `tests/test_i18n.py` lê o código e falha se faltar a tradução de algum `tr("...")`.

A língua vale para a mensagem que está sendo tratada: `event_message` chama `set_language` e tudo o que roda a partir
dali (tarefas e `asyncio.to_thread` incluídos) enxerga a mesma língua, sem passar o contexto de função em função.
"""
from __future__ import annotations

import json
import os
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
from typing import Any, Iterator, Optional

__all__ = ("DEFAULT", "LANGUAGES", "current_language", "data_file", "language", "ordinal", "parse_language", "set_language", "tr")

DEFAULT = "pt"
LANGUAGES = {"pt": "português", "en": "English"}
_NAMES = {
    "pt": ("pt", "pt-br", "ptbr", "br", "português", "portugues", "portuguese"),
    "en": ("en", "en-us", "en-gb", "eng", "inglês", "ingles", "english"),
}
_DATA = "braybotinho/data"

_current: ContextVar[str] = ContextVar("braybotinho_language", default=DEFAULT)


def current_language() -> str:
    return _current.get()


def set_language(code: Optional[str]) -> None:
    _current.set(code if code in LANGUAGES else DEFAULT)


@contextmanager
def language(code: str) -> Iterator[None]:
    token = _current.set(code if code in LANGUAGES else DEFAULT)
    try:
        yield
    finally:
        _current.reset(token)


def parse_language(text: str) -> Optional[str]:
    """O código da língua a partir do que a pessoa digitou ("inglês", "EN", "pt-br"), ou None."""
    text = text.strip().lower()
    return next((code for code, names in _NAMES.items() if text in names), None)


@lru_cache(maxsize=None)
def catalog(code: str) -> dict[str, str]:
    if code == DEFAULT:
        return {}
    with open(f"{_DATA}/{code}/textos.json", encoding="utf-8") as file:
        return json.load(file)


def tr(text: str, /, **values: Any) -> str:
    """O texto na língua do canal, com os `{valores}` preenchidos."""
    template = catalog(_current.get()).get(text, text)
    return template.format(**values) if values else template


def ordinal(number: int) -> str:
    if _current.get() != "en":
        return f"{number}º"
    suffix = "th" if number % 100 in (11, 12, 13) else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


def data_file(name: str) -> str:
    """Caminho de um arquivo de conteúdo (piadas, frases...) na língua do canal, ou o em português se não houver."""
    path = f"{_DATA}/{_current.get()}/{name}"
    return path if _current.get() != DEFAULT and os.path.exists(path) else f"{_DATA}/{name}"
