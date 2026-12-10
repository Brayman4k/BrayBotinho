# -*- coding: utf-8 -*-
import pytest

from tests.conftest import run


@pytest.fixture
def translated(monkeypatch):
    from braybotinho.services.translator import Translator

    calls = []

    async def fake(self, *, text, source="auto", target="pt"):
        calls.append((source, target, text))
        return f"[{source}->{target}] {text}"

    monkeypatch.setattr(Translator, "translate", fake)
    return calls


@pytest.mark.parametrize("content, expected", [
    ("how are you?", ("auto", "pt", "how are you?")),
    ("->inglês bom dia", ("auto", "en", "bom dia")),
    ("->en bom dia", ("auto", "en", "bom dia")),
    ("inglês->japonês good night", ("en", "ja", "good night")),
    ("en->ko thank you", ("en", "ko", "thank you")),
    ("ingles-> hello", ("en", "pt", "hello")),
    ("para espanhol eu te amo", ("auto", "es", "eu te amo")),
    ("Chinês->português 你好", ("zh-CN", "pt", "你好")),
    ("para onde vamos?", ("auto", "pt", "para onde vamos?")),  # "onde" não é idioma: traduz a frase toda
])
async def test_translate_languages(bot, translated, content, expected):
    await run(bot, "translate", content=content)
    assert translated == [expected]


async def test_translate_lists_languages_and_rejects_unknown(bot, translated):
    reply = (await run(bot, "translate", content="idiomas"))[0]
    assert "inglês (en)" in reply and "japonês (ja)" in reply and len(reply) < 450
    assert "não conheço o idioma \"klingon\"" in (await run(bot, "translate", content="klingon->pt qapla"))[0]
    assert translated == []


@pytest.mark.parametrize("typed, sent, answer, reply", [
    ("12,50 x 3", "12.50 * 3", "37.5", "37,5"),
    ("15% de 200", "15% * 200", "30", "30"),
    ("10 km para mi", "10 km to mi", "6.214 mi", "6,214 mi"),
    ("raiz(144)", "sqrt(144)", "12", "12"),
    ("max(1,2)", "max(1,2)", "2", "2"),
])
async def test_math_understands_brazilian_style(bot, monkeypatch, typed, sent, answer, reply):
    from braybotinho.services.math import Math

    seen = []

    async def fake(self, *, expression, precision=4):
        seen.append(expression)
        return answer

    monkeypatch.setattr(Math, "evaluate", fake)
    assert await run(bot, "math", content=typed) == [reply]
    assert seen == [sent]


async def test_help_shows_examples_and_link(bot, monkeypatch):
    from braybotinho import config

    monkeypatch.setattr(config, "site_url", "https://braybotinho.com.br")
    reply = (await run(bot, "help", content="t"))[0]
    assert "ex: %t how are you?, %t ->inglês bom dia" in reply
    assert reply.endswith("mais exemplos: https://braybotinho.com.br/comandos#cmd-translate")
    assert len(reply) < 450


@pytest.mark.parametrize("typed, reply", [
    ("2 horas para minutos", "120 minutos (2h)"),
    ("90 minutos em horas", "1,5 horas (1h30min)"),
    ("5400 segundos para horas", "1,5 horas (1h30min)"),
    ("1h30 para minutos", "90 minutos (1h30min)"),
    ("2 horas e 15 minutos pra segundos", "8.100 segundos (2h15min)"),
    ("1:02:03 para segundos", "3.723 segundos (1h02min03s)"),
    ("45 segundos para minutos", "0,75 minutos"),
    ("100 horas para dias", "4,1667 dias (4d04h)"),
    ("2 dias para horas", "48 horas (2d)"),
    ("1 dia e 2 horas para minutos", "1.560 minutos (1d02h)"),
    ("1000000 segundos para dias", "11,5741 dias (11d13h46min40s)"),
])
async def test_math_converts_time_without_the_api(bot, monkeypatch, typed, reply):
    from braybotinho.services.math import Math

    async def fake(self, *, expression, precision=4):
        raise AssertionError("não devia chamar o math.js")

    monkeypatch.setattr(Math, "evaluate", fake)
    assert await run(bot, "math", content=typed) == [reply]
