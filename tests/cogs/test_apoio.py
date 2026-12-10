# -*- coding: utf-8 -*-
from datetime import datetime
from zoneinfo import ZoneInfo

from tests.conftest import run


def test_parse_reais():
    from braybotinho.models.support import parse_reais

    assert parse_reais("10") == 1000
    assert parse_reais("10,50") == 1050
    assert parse_reais("R$ 1.000,00") == 100000
    assert parse_reais("1.000") == 100000
    assert parse_reais("2.5") == 250
    assert parse_reais("0") is None and parse_reais("dez") is None and parse_reais("-5") is None


async def test_only_the_owner_records_supports(bot):
    from braybotinho.models import support

    assert await run(bot, "addapoio", "fulano", value="10") == []
    reply = (await run(bot, "addapoio", "@Ciclano", value="25,50", author="dev"))[0]
    assert reply.startswith("apoio de ciclano registrado") and "25" not in reply
    assert support.total("ciclano") == 2550
    assert (await run(bot, "addapoio", "beltrano", value="abc", author="dev"))[0].startswith("para usar")
    assert (await run(bot, "delapoio", "ciclano", author="dev"))[0] == "apaguei o último apoio de ciclano"
    assert (await run(bot, "delapoio", "ciclano", author="dev"))[0] == "não tem nenhum apoio registrado de ciclano"


def test_supporters_ranking_by_period(bot):
    from braybotinho.ext.database import db
    from braybotinho.models import support

    for name, cents, when in (
        ("ana", 500, "2026-12-05T12:00:00"),      # este mês
        ("bia", 3000, "2026-03-01T12:00:00"),     # este ano
        ("bia", 100, "2026-12-01T03:30:00"),      # 1º de dezembro, 0h30 em Brasília: já é dezembro
        ("caio", 9000, "2025-06-01T12:00:00"),    # ano passado
        ("davi", 200, "2026-11-30T23:00:00"),     # 30/11 20h em Brasília: novembro
    ):
        db.execute("INSERT INTO supports (name, amount_cents, created_on) VALUES (?, ?, ?)", (name, cents, when))
    now = datetime(2026, 12, 10, 15, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    assert support.top("mensal", now=now) == ["ana", "bia"]
    assert support.top("anual", now=now) == ["bia", "ana", "davi"]
    assert support.top("geral", now=now) == ["caio", "bia", "ana", "davi"]


async def test_owner_commands_are_hidden_from_help(bot):
    reply = (await run(bot, "help"))[0]
    assert "dono" not in reply.lower()
