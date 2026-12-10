# -*- coding: utf-8 -*-
from tests.conftest import run


async def test_joke(bot):
    reply = (await run(bot, "piada"))[0]
    assert reply.endswith(" 4Head") and len(reply) > len(" 4Head")


async def test_sadcat(bot):
    reply = (await run(bot, "sadcat"))[0]
    assert reply


def test_jokes_file_has_no_empty_lines():
    with open("braybotinho/data/jokes.txt", encoding="utf-8") as file:
        lines = file.read().splitlines()
    assert lines and all(line.strip() for line in lines)


async def test_curiosidade_translated(bot, http, monkeypatch):
    http.add("uselessfacts.jsph.pl", {"text": "Honey  never spoils.", "language": "en"})
    rand = bot.get_command("curiosidade").component
    seen = []

    async def translate(*, text, source="auto", target="pt"):
        seen.append((text, source, target))
        return "O mel nunca estraga."

    monkeypatch.setattr(rand.translator_api, "translate", translate)
    assert await run(bot, "fato") == ["🤓 você sabia? O mel nunca estraga."]
    assert seen == [("Honey never spoils.", "en", "pt")]


async def test_curiosidade_without_translation(bot, http, monkeypatch):
    http.add("uselessfacts.jsph.pl", {"text": "Honey never spoils."})
    rand = bot.get_command("curiosidade").component

    async def translate(**kwargs):
        return None

    monkeypatch.setattr(rand.translator_api, "translate", translate)
    assert await run(bot, "curiosidade") == ["🤓 (não consegui traduzir agora) Honey never spoils."]


async def test_curiosidade_site_down(bot, http):
    http.add("uselessfacts.jsph.pl", "erro", status=503)
    assert (await run(bot, "curiosidade"))[0].startswith("não consegui buscar uma curiosidade")
