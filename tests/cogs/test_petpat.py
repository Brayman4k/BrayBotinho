# -*- coding: utf-8 -*-
"""O presente do jogo PetPat. Os códigos fixos são os mesmos do teste do jogo (`tests/chat.test.ts`)."""
import json
import re

import pytest

from braybotinho.ext.i18n import language
from braybotinho.models.user import UserModel
from tests.conftest import run

CODES = {"2026-12-24": "COELHO-7255", "2026-12-25": "TIGRE-5636", "2026-12-31": "KOALA-7589", "2027-01-01": "OVELHA-1985", "2028-02-29": "KOALA-6921"}


@pytest.fixture
def petpat(bot, monkeypatch):
    """O módulo que o bot carregou, com o banco sem carinhos e o dia fixo (muda com `petpat.go(dia)`)."""
    module = bot.get_command("petpat")._callback.__globals__["petpat"]
    module.db.execute("DELETE FROM petpat_pats")
    module.go = lambda day: monkeypatch.setattr(module, "chat_day", lambda: day)
    module.go("2026-12-24")
    return module


def test_codes_are_the_ones_of_the_game():
    from braybotinho.services.petpat import code_of

    assert {day: code_of(day) for day in CODES} == CODES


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


async def test_the_code_comes_with_the_fifteenth_pat(bot, petpat):
    replies = [(await run(bot, "petpat", author_id=f"p{n // 3}"))[0] for n in range(15)]
    assert not any("COELHO" in reply for reply in replies[:14])
    code = f"o chat encheu {petpat.visitor_of('2026-12-24')} de carinho! 🎁 Presente no PetPat: COELHO-7255 (vale até amanhã em petpat.braybotinho.com.br)"
    assert replies[14] == code
    # quem chega depois também recebe, e quem já fez os seus vê de novo
    assert await run(bot, "petpat", author_id="tarde") == [code] == await run(bot, "petpat", author_id="p0")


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
    assert longest + 200 < 500


def test_the_day_is_the_one_of_brasilia():
    from braybotinho.services.petpat import BRASILIA, chat_day

    assert re.fullmatch(r"\d{4}-\d\d-\d\d", chat_day()) and BRASILIA.utcoffset(None).total_seconds() == -3 * 3600
