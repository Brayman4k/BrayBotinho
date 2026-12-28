# -*- coding: utf-8 -*-
"""A visita do jogo PetPat. O programa que recebe os presentes tem os testes dele no jogo (`server/test_account.py`)."""
import asyncio
import json
import re
import time
from types import SimpleNamespace as NS

import pytest

from braybotinho.ext.i18n import language, set_language
from braybotinho.models.user import UserModel, flush_activity
from tests.conftest import run

DAY = "2026-12-24"
SITE = "petpat.braybotinho.com.br"


@pytest.fixture
async def petpat(bot, monkeypatch, http):
    """O módulo com o banco sem visitas, o dia fixo (muda com `petpat.go(dia)`) e o que o bot fala sozinho em `petpat.said`."""
    from braybotinho.models.channel import ChannelModel

    module = bot.get_command("petpat")._callback.__globals__["petpat"]
    for table in ("petpat_visits", "petpat_people"):
        module.db.execute(f"DELETE FROM {table}")
    module.forget()
    module.go = lambda day: monkeypatch.setattr(module, "chat_day", lambda: day)
    module.go(DAY)
    module.said = []

    async def send_to(name, content):
        module.said.append((name, content))

    monkeypatch.setattr(bot, "send_to", send_to)
    bot.channels = {"canal": ChannelModel(id="1", name="canal"), "outro": ChannelModel(id="2", name="outro")}
    monkeypatch.setattr(module, "GIFTS", "http://jogo.test/presentes")
    monkeypatch.setattr(module, "_later", None)
    http.add("jogo.test", {"known": ["p1", "p2"]})
    yield module
    module.forget()
    set_language(None)


def told(http):
    return [call.json for call in http.calls if "jogo.test" in call.url]


async def visit(petpat, bot, *people, channel="1", day=DAY):
    """Uma visita inteira, sem esperar os 10 minutos."""
    first, *others = people
    assert petpat.arrive(channel, first, day)
    for person in others:
        await petpat.hear(channel, person, person)
    await petpat.stay(bot, channel, day, time.time())


def test_visitors():
    from braybotinho.services.petpat import VISITORS, visitor_of

    assert len(VISITORS) >= 432 and all(re.match("[ao] ", v["pt"]) and v["en"].startswith("the ") for v in VISITORS)
    assert visitor_of("2026-12-24") == visitor_of("2026-12-24")
    assert len({visitor_of(f"2027-01-{day:02d}") for day in range(1, 32)}) > 25
    with language("en"):
        assert visitor_of("2026-12-24").startswith("the ")


async def test_the_first_call_brings_the_visitor_and_the_next_ones_say_it_is_here(bot, petpat):
    visitor = petpat.visitor_of(DAY)
    assert await run(bot, "petpat", author_id="p1") == [
        f"{visitor} veio visitar o chat! 🐾 Quem conversar nos próximos 10 minutos e entrar com a Twitch em {SITE} ganha uma visita no jogo PetPat"
    ]
    assert petpat.visited("1") and not petpat.visited("2")
    until = petpat.db.fetchone("SELECT until FROM petpat_visits")["until"]
    assert 590 < until - time.time() <= 600
    for person in ("p1", "p2"):
        assert await run(bot, "petpat", author_id=person) == [
            f"a visita do PetPat ainda está no chat 🐾 Quem conversar até ela ir embora e entrar com a Twitch em {SITE} ganha uma visita no jogo"
        ]


async def test_who_chatted_gets_the_gift(bot, petpat, http):
    await visit(petpat, bot, "p1", "p2", "p3", "p3")
    visitor = petpat.visitor_of(DAY)
    assert petpat.said == [("canal", f"{visitor} foi embora feliz! 🎁 2 pessoas ganharam uma visita no PetPat. Para ganhar na próxima vez, entre com a Twitch em {SITE}")]
    assert told(http) == [{"day": DAY, "to": ["p1", "p2", "p3"]}]
    # entregue, o bot não guarda mais quem conversou
    assert petpat.db.fetchone("SELECT COUNT(*) AS n FROM petpat_people")["n"] == 0 and not petpat.visited("1")
    # quem fala depois não entra, e o canal só tem outra no dia seguinte
    await petpat.hear("1", "tarde", "tarde")
    assert await run(bot, "petpat", author_id="tarde") == [f"a visita de hoje já foi embora, amanhã tem outra 🐾 Enquanto isso, conheça o jogo PetPat: {SITE}"]
    petpat.go("2026-12-25")
    assert "veio visitar" in (await run(bot, "petpat", author_id="tarde"))[0]


@pytest.mark.parametrize("known, words", [(["p1"], "🎁 1 pessoa ganhou uma visita"), ([], "🐾 Para ganhar uma visita no jogo PetPat na próxima vez")])
async def test_few_or_no_winners(bot, petpat, http, known, words):
    http.add("jogo.test", {"known": known})
    await visit(petpat, bot, "p1", "p2", "p3")
    assert words in petpat.said[0][1]


async def test_a_single_person_is_enough(bot, petpat, http):
    http.add("jogo.test", {"known": ["p1"]})
    await visit(petpat, bot, "p1")
    assert "🎁 1 pessoa ganhou uma visita" in petpat.said[0][1] and told(http) == [{"day": DAY, "to": ["p1"]}]
    assert petpat.db.fetchone("SELECT COUNT(*) AS n FROM petpat_people")["n"] == 0
    assert "a visita de hoje já foi embora" in (await run(bot, "petpat", author_id="p1"))[0]


async def test_other_bots_do_not_count(bot, petpat, http):
    petpat.arrive("1", "p1", DAY)
    for name in ("Nightbot", "StreamElements"):
        await petpat.hear("1", name, name)
    await petpat.stay(bot, "1", DAY, time.time())
    assert told(http) == [{"day": DAY, "to": ["p1"]}]


async def test_messages_of_the_chat_are_heard(bot, petpat, monkeypatch):
    from braybotinho.ext.config import config

    petpat.arrive("1", "p1", DAY)

    def message(author, text, *, id, shared=None):
        return NS(id=id, text=text, source_broadcaster=shared, broadcaster=NS(id="1", name="canal"), chatter=NS(id=author, name=author, color=None))

    async def nothing(ctx):
        return True

    monkeypatch.setattr(bot, "run_custom_command", nothing)
    monkeypatch.setattr(bot, "listeners", [])
    monkeypatch.setattr(bot, "get_context", lambda payload: NS(author=NS(id=payload.chatter.id, name=payload.chatter.name, color=None), message=NS(content=payload.text), channel=payload.broadcaster, user=None))
    await bot.event_message(message("p2", "oi gente", id="m1"))
    await bot.event_message(message("p3", "de outro chat", id="m2", shared=NS(id="9")))
    await bot.event_message(message(str(config.bot_id), "eu mesmo", id="m3"))
    bot.channels["canal"].online = False
    await bot.event_message(message("p4", "bot pausado", id="m4"))
    flush_activity()  # não sobra para outros testes
    assert [row["user_id"] for row in petpat.db.execute("SELECT user_id FROM petpat_people ORDER BY user_id").fetchall()] == ["p1", "p2"]


async def test_without_an_answer_it_tries_again(bot, petpat, http, monkeypatch):
    monkeypatch.setattr(petpat, "RETRY", (0, 0))
    http.add("jogo.test", status=503)
    await visit(petpat, bot, "p1", "p2", "p3")
    assert "chega sozinha para quem conversou e já entrou com a Twitch" in petpat.said[0][1]
    assert petpat._unsent(DAY) == ["p1", "p2", "p3"]
    http.add("jogo.test", {"known": []})
    await asyncio.wait_for(petpat._later, 5)
    assert petpat._unsent(DAY) == [] and told(http)[-1]["to"] == ["p1", "p2", "p3"]


async def test_gives_up_after_a_while(bot, petpat, http, monkeypatch):
    monkeypatch.setattr(petpat, "RETRY", (0, 0))
    http.add("jogo.test", status=503)
    await visit(petpat, bot, "p1", "p2", "p3")
    # o bot reiniciou sem resposta: tenta de novo, e no fim não guarda ninguém
    petpat._later.cancel()
    petpat._later = None
    assert petpat.waiting(bot) == []
    await asyncio.wait_for(petpat._later, 5)
    assert len(told(http)) == 3 and petpat._days_owed() == []


async def test_a_visit_goes_on_after_the_bot_restarts(bot, petpat, http):
    petpat.arrive("1", "p1", DAY)
    await petpat.hear("1", "p2", "p2")
    petpat.arrive("2", "x1", DAY)
    petpat.forget()
    assert not petpat.visited("1")
    # a do outro canal acabou faz tempo: entrega, mas não fala
    petpat.db.execute("UPDATE petpat_visits SET until = ? WHERE channel_id = '2'", (time.time() - 3600,))
    petpat.db.execute("UPDATE petpat_visits SET until = ? WHERE channel_id = '1'", (time.time() + 0.3,))
    for person in ("x2", "x3"):
        petpat.db.execute("INSERT INTO petpat_people (day, channel_id, user_id) VALUES (?, '2', ?)", (DAY, person))
    tasks = petpat.waiting(bot)
    assert petpat.visited("1")
    await petpat.hear("1", "p3", "p3")
    await asyncio.wait_for(asyncio.gather(*tasks), 5)
    assert [name for name, _ in petpat.said] == ["canal"]
    assert [call["to"] for call in told(http)] == [["x1", "x2", "x3"], ["p1", "p2", "p3"]]


async def test_each_channel_has_its_own_visit(bot, petpat, http):
    petpat.arrive("2", "p1", DAY)
    await visit(petpat, bot, "p1", "p2", "p3")
    # a do outro canal ainda não acabou
    assert petpat.visited("2") and petpat._unsent(DAY) == []
    assert [tuple(row) for row in petpat.db.execute("SELECT channel_id, user_id FROM petpat_people").fetchall()] == [("2", "p1")]


async def test_midnight_does_not_end_a_visit(bot, petpat):
    assert petpat.arrive("1", "p1", DAY)
    assert petpat.arrive("2", "p9", "2026-12-25")
    assert petpat.arrive("1", "p1", "2026-12-25") is None
    assert petpat.db.fetchone("SELECT COUNT(*) AS n FROM petpat_people WHERE day = ?", (DAY,))["n"] == 1
    petpat.forget()
    assert petpat.arrive("1", "p1", "2026-12-26")
    assert petpat.db.fetchone("SELECT COUNT(*) AS n FROM petpat_people WHERE day = ?", (DAY,))["n"] == 0


async def test_who_has_pets_pets_them_and_brings_no_visitor(bot, petpat):
    owner = UserModel.get_or_create("dono", name="dono")
    if not owner.pets:
        owner.add_pet(specie=next(iter(json.load(open("braybotinho/data/pets.json", encoding="utf-8")))))
    call = lambda: run(bot, "petpat", author="dono", author_id="dono", user=True)
    before = await call()
    assert before[0].startswith("você fez carinho em ") and before[0].endswith(SITE) and not petpat.visited("1")
    petpat.arrive("1", "p1", DAY)
    assert await call() == before


async def test_the_address_fits_after_many_pets(bot):
    some = bot.get_command("petpat")._callback.__globals__["_some_pets"]
    assert some(["Rex 🐶", "Mimi 🐱"]) == "Rex 🐶 Mimi 🐱"
    assert len(some(["x" * 32] * 40)) <= 300 and some(["x" * 32] * 40).endswith("...")


async def test_in_english(bot, petpat):
    bot.channels["canal"].language = "en"
    with language("en"):
        assert "came to visit the chat" in (await run(bot, "petpat", author_id="p1"))[0]
    for person in ("p2", "p3"):
        await petpat.hear("1", person, person)
    await petpat.stay(bot, "1", DAY, time.time())
    assert "2 people got a visitor" in petpat.said[0][1]


async def test_replies_fit_in_the_chat(petpat):
    longest = max(len(name) for visitor in petpat.VISITORS for name in visitor.values())
    assert longest + 250 < 500


def test_the_day_is_the_one_of_brasilia():
    from braybotinho.services.petpat import BRASILIA, chat_day

    assert re.fullmatch(r"\d{4}-\d\d-\d\d", chat_day()) and BRASILIA.utcoffset(None).total_seconds() == -3 * 3600


FISH = {"known": True, "most": 3, "minutes": 15, "fish": {"rarity": "rare", "pt": "Peixe-gato", "en": "Catfish"}, "prize": True, "left": 2, "wait": 0}


async def test_fishing_says_how_many_are_left_and_how_long_to_wait(bot, petpat, http, monkeypatch):
    monkeypatch.setattr(petpat, "FISHING", "http://jogo.test/pescada")
    http.add("jogo.test", FISH)
    assert await run(bot, "pescar", author_id="p1") == [
        f"você pescou: Peixe-gato (raro)! 🎣 Dá para pescar mais 2 agora (até 3 a cada 15 minutos). O peixe e as moedas vão para o seu abrigo no jogo PetPat: {SITE}"
    ]
    assert told(http) == [{"who": "p1"}]
    http.add("jogo.test", {**FISH, "prize": False, "left": 0, "wait": 841})
    assert await run(bot, "pescar", author_id="p1") == [
        f"você pescou: Peixe-gato (raro)! 🎣 Você pode pescar de novo em 15 minutos (até 3 a cada 15 minutos). O peixe vai para o seu abrigo no jogo PetPat: {SITE}"
    ]
    for wait, words in ((481, "9 minutos"), (60, "1 minuto"), (40, "40 segundos"), (1, "1 segundo")):
        http.add("jogo.test", {"known": True, "most": 3, "minutes": 15, "fish": None, "left": 0, "wait": wait})
        assert await run(bot, "pescar", author_id="p1") == [
            f"calma, os peixes estão descansando 🎣 São até 3 a cada 15 minutos, e você pode pescar de novo em {words}. Enquanto isso, dá para pescar no jogo PetPat: {SITE}"
        ]
    with language("en"):
        assert "you can fish again in 1 second." in (await run(bot, "pescar", author_id="p1"))[0]


async def test_fishing_says_how_long_it_is_and_how_rare_that_is(bot, petpat, http, monkeypatch):
    monkeypatch.setattr(petpat, "FISHING", "http://jogo.test/pescada")
    http.add("jogo.test", {**FISH, "fish": {**FISH["fish"], "size": 42.7, "sized": "uncommon"}})
    [text] = await run(bot, "pescar", author_id="p1")
    assert text.startswith("você pescou: Peixe-gato (raro)! 🎣 Mede 42,7 cm, tamanho incomum. Dá para pescar mais 2")
    with language("en"):
        assert "Catfish (rare)! 🎣 It is 42.7 cm long, uncommon size. You can catch 2 more" in (await run(bot, "pescar", author_id="p1"))[0]
    http.add("jogo.test", {**FISH, "fish": {**FISH["fish"], "size": 1000.0, "sized": "legendary"}})
    assert "Mede 1000 cm, tamanho lendário." in (await run(bot, "pescar", author_id="p1"))[0]


async def test_fishing_needs_the_account_of_the_game(bot, petpat, http, monkeypatch):
    monkeypatch.setattr(petpat, "FISHING", "http://jogo.test/pescada")
    http.add("jogo.test", {"known": False})
    assert await run(bot, "pescar", author_id="p1") == [
        f"para pescar aqui, a sua Twitch precisa estar conectada ao jogo PetPat 🎣 Entre com ela em {SITE} e use %pescar de novo"
    ]


@pytest.mark.parametrize("status, body", [(503, {}), (200, {}), (200, {"known": True}), (200, {**FISH, "fish": {"rarity": "rare"}}), (200, {**FISH, "fish": {**FISH["fish"], "size": "grande"}})])
async def test_fishing_without_an_answer_still_shows_the_game(bot, petpat, http, monkeypatch, status, body):
    monkeypatch.setattr(petpat, "FISHING", "http://jogo.test/pescada")
    http.add("jogo.test", body, status=status)
    [text] = await run(bot, "pescar", author_id="p1")
    assert text.startswith("os peixes não querem saber") and text.endswith(SITE)
