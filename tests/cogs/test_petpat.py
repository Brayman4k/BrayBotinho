# -*- coding: utf-8 -*-
"""O presente do jogo PetPat. O programa que o recebe tem os testes dele no jogo (`server/test_account.py`)."""
import asyncio
import json
import re

import pytest

from braybotinho.ext.i18n import language
from braybotinho.models.user import UserModel
from tests.conftest import run

DAY = "2026-12-24"
GOAL = "🎁 Quem fez carinho ganhou uma visita no PetPat, que chega sozinha para quem entrar com a Twitch em petpat.braybotinho.com.br"


@pytest.fixture
def petpat(bot, monkeypatch, http):
    """O módulo que o bot carregou, com o banco sem carinhos e o dia fixo (muda com `petpat.go(dia)`)."""
    module = bot.get_command("petpat")._callback.__globals__["petpat"]
    module.db.execute("DELETE FROM petpat_pats")
    module.go = lambda day: monkeypatch.setattr(module, "chat_day", lambda: day)
    module.go(DAY)
    monkeypatch.setattr(module, "GIFTS", "http://jogo.test/presentes")
    monkeypatch.setattr(module, "_later", None)
    http.add("jogo.test", {"known": ["p0", "tarde"]})
    return module


def told(http):
    return [call.json for call in http.calls if "jogo.test" in call.url]


def test_visitors():
    from braybotinho.services.petpat import VISITORS, visitor_of

    assert len(VISITORS) >= 432 and all(re.match("[ao] ", v["pt"]) and v["en"].startswith("the ") for v in VISITORS)
    assert visitor_of("2026-12-24") == visitor_of("2026-12-24")
    assert len({visitor_of(f"2027-01-{day:02d}") for day in range(1, 32)}) > 25
    with language("en"):
        assert visitor_of("2026-12-24").startswith("the ")


async def test_three_pats_a_day_for_each_person(bot, petpat):
    visitor = petpat.visitor_of("2026-12-24")
    assert await run(bot, "petpat", author_id="p1") == [f"você fez carinho n{visitor}! 🐾 1 de 15 para o presente do PetPat"]
    await run(bot, "petpat", author_id="p1")
    assert "3 de 15" in (await run(bot, "petpat", author_id="p1"))[0]
    full = "você já fez seus 3 carinhos de hoje, chame mais gente! 🐾 3 de 15 para o presente do PetPat"
    assert await run(bot, "petpat", author_id="p1") == [full]
    assert "4 de 15" in (await run(bot, "petpat", author_id="p2"))[0]
    petpat.go("2026-12-25")
    assert "1 de 15" in (await run(bot, "petpat", author_id="p1"))[0]
    assert petpat.db.fetchone("SELECT COUNT(*) AS n FROM petpat_pats WHERE day = '2026-12-24'")["n"] == 0


async def test_the_gift_comes_with_the_fifteenth_pat(bot, petpat, http):
    replies = [(await run(bot, "petpat", author_id=f"p{n // 3}"))[0] for n in range(15)]
    assert not any("🎁" in reply for reply in replies[:14])
    full = f"o chat encheu {petpat.visitor_of(DAY)} de carinho! "
    assert replies[14] == full + GOAL
    assert told(http) == [{"day": DAY, "to": ["p0", "p1", "p2", "p3", "p4"]}]
    # quem chega depois também ganha, e cada um sabe se falta entrar no jogo com a Twitch
    assert await run(bot, "petpat", author_id="tarde") == [full + "🎁 Sua visita no PetPat chega sozinha à porta do seu abrigo"]
    assert await run(bot, "petpat", author_id="sem") == [full + "🎁 Para receber sua visita no PetPat, entre com a Twitch em petpat.braybotinho.com.br nos próximos 7 dias"]
    assert [call["to"] for call in told(http)[1:]] == [["tarde"], ["sem"]]
    assert petpat._unsent(DAY) == []


async def test_only_who_took_part_gets_it(petpat):
    for n in range(15):
        petpat.pat("1", f"p{n // 3}", DAY)
    petpat.pat("2", "outro", DAY)
    assert sorted(petpat._unsent(DAY)) == ["p0", "p1", "p2", "p3", "p4"]
    assert petpat.pat("1", "p0", DAY) == (False, 15)
    assert petpat.pat("1", "tarde", DAY) == (True, 16)
    assert petpat.pat("1", "tarde", DAY) == (False, 16)


async def test_without_an_answer_it_tries_again(bot, petpat, http, monkeypatch):
    monkeypatch.setattr(petpat, "RETRY", (0, 0))
    http.add("jogo.test", status=503)
    for n in range(15):
        reply = (await run(bot, "petpat", author_id=f"p{n // 3}"))[0]
    assert reply.endswith(GOAL)
    assert len(petpat._unsent(DAY)) == 5
    http.add("jogo.test", {"known": []})
    await asyncio.wait_for(petpat._later, 5)
    assert petpat._unsent(DAY) == [] and told(http)[-1]["to"] == ["p0", "p1", "p2", "p3", "p4"]


async def test_each_channel_has_its_own_count(petpat):
    assert petpat.pat("1", "a", "2026-12-24") == (True, 1)
    assert petpat.pat("2", "a", "2026-12-24") == (True, 1)
    assert petpat.pat("1", "b", "2026-12-24") == (True, 2)


async def test_own_pets_are_still_petted(bot, petpat):
    owner = UserModel.get_or_create("dono", name="dono")
    if not owner.pets:
        owner.add_pet(specie=next(iter(json.load(open("braybotinho/data/pets.json", encoding="utf-8")))))
    reply = (await run(bot, "petpat", author="dono", author_id="dono", user=True))[0]
    assert reply.startswith("você fez carinho em ") and " | você fez carinho n" in reply and "1 de 15" in reply


async def test_in_english(bot, petpat):
    with language("en"):
        assert (await run(bot, "petpat", author_id="e1"))[0].startswith("you petted the ")


async def test_replies_fit_in_the_chat(petpat):
    longest = max(len(name) for visitor in petpat.VISITORS for name in visitor.values())
    assert longest + 250 < 500


def test_the_day_is_the_one_of_brasilia():
    from braybotinho.services.petpat import BRASILIA, chat_day

    assert re.fullmatch(r"\d{4}-\d\d-\d\d", chat_day()) and BRASILIA.utcoffset(None).total_seconds() == -3 * 3600
