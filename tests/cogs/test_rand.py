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
