# -*- coding: utf-8 -*-
"""%lojinha e %comprar: centímetros a mais ou a menos no %penis, %biceps e %boga, pagos com cookies."""
import asyncio
from types import SimpleNamespace as NS

import pytest

from braybotinho.models import shop
from braybotinho.models.user import UserModel
from tests.conftest import run


def give_cookies(user_id: str, name: str, amount: int) -> None:
    user = UserModel.get_or_create(user_id, name=name)
    user.update_cookie(earnings=amount)


@pytest.mark.parametrize("text, expected", [
    ("penis+", ("penis+", 1)),
    ("+penis 3", ("penis+", 3)),
    ("aumentar biceps 2", ("biceps+", 2)),
    ("diminuir 2cm de boga", ("boga-", 2)),
    ("toba -", ("boga-", 1)),
    ("boga+", None),  # a boga só diminui
    ("penis", None),
    ("xablau+", None),
    ("penis+ 0", None),
])
def test_parse(text, expected):
    assert shop.parse(text) == expected


async def test_lojinha_lists_the_items(bot):
    [reply] = await run(bot, "lojinha")
    assert "100 🍪 cada 1cm" in reply
    for key in ("penis+", "penis-", "biceps+", "biceps-", "boga-"):
        assert f"%comprar {key}" in reply


async def test_buying_changes_the_measure_and_costs_cookies(bot):
    interact = bot.get_command("penis")._callback.__globals__
    base = interact["biceps_size"]("comprador")
    give_cookies("9101", "comprador", 350)
    [reply] = await run(bot, "comprar", item="biceps+ 3", author="comprador", author_id="9101", user=True)
    assert reply == f"você aumentou 3cm por 300 cookies, seu %biceps agora tem {base + 3}cm 🛒"
    assert UserModel.get("9101").cookies.stocked == 50
    [reply] = await run(bot, "biceps", author="comprador", author_id="9101", user=True)
    assert reply.startswith(f"você tem {base + 3}cm de bíceps") and reply.endswith("(+3cm da loja)")
    # sem cookies para mais uma
    [reply] = await run(bot, "comprar", item="biceps+", author="comprador", author_id="9101", user=True)
    assert reply == "custa 100 cookies e você tem 50 estocados (%stock para estocar)"


async def test_buying_respects_the_limits(bot):
    interact = bot.get_command("penis")._callback.__globals__
    base = interact["boga_diameter"]("limitado")
    give_cookies("9102", "limitado", 10_000)
    [reply] = await run(bot, "comprar", item=f"boga- {base}", author="limitado", author_id="9102", user=True)
    assert reply == f"dá para comprar no máximo {base - 1}cm disso, seu %boga está com {base}cm" or base == 1
    if base > 1:
        await run(bot, "comprar", item=f"boga- {base - 1}", author="limitado", author_id="9102", user=True)
    [reply] = await run(bot, "comprar", item="boga-", author="limitado", author_id="9102", user=True)
    assert reply == "seu %boga já está no mínimo da loja (1cm)"


async def test_rankings_count_what_was_bought(bot):
    interact = bot.get_command("penis")._callback.__globals__
    give_cookies("9103", "baixinho", 5000)
    give_cookies("9104", "altao", 0)
    for user_id, name in (("9103", "baixinho"), ("9104", "altao")):
        await run(bot, "penis", author=name, author_id=user_id, user=True, channel="lojacanal")
    a, b = interact["penis_length"]("baixinho"), interact["penis_length"]("altao")
    needed = max(0, b - a + 1)
    if needed:
        await run(bot, "comprar", item=f"penis+ {needed}", author="baixinho", author_id="9103", user=True, channel="lojacanal")
    [reply] = await run(bot, "rankpenis", channel="lojacanal")
    assert reply.index("baixinho") < reply.index("altao")
