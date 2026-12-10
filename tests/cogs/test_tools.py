# -*- coding: utf-8 -*-
from tests.conftest import run

CHANNEL = {"emote_set": {"emotes": [
    {"id": "A1", "name": "TriSad", "data": {"animated": True, "owner": {"display_name": "dono1"}}},
    {"id": "A2", "name": "Pepega", "data": {"animated": False, "owner": {"display_name": "rupusen"}}},
]}}
GLOBAL = {"emotes": [{"id": "G1", "name": "WAYTOODANK", "data": {"animated": True}}]}
SEARCH = {"data": {"emotes": {"items": [
    {"id": "S1", "name": "catjamcopia", "animated": True, "owner": {"display_name": "x"}},
    {"id": "S2", "name": "catJAM", "animated": True, "owner": {"display_name": "original"}},
]}}}


def seventv(http, channel=CHANNEL):
    http.add("7tv.io/v3/users/twitch/1", channel)
    http.add("7tv.io/v3/emote-sets/global", GLOBAL)
    http.add("7tv.io/v3/gql", SEARCH)


async def test_emote_from_channel(bot, http):
    seventv(http)
    assert await run(bot, "emote", "trisad") == ["TriSad (de dono1, animado) está neste canal: https://7tv.app/emotes/A1"]
    assert await run(bot, "7tv", "Pepega") == ["Pepega (de rupusen) está neste canal: https://7tv.app/emotes/A2"]


async def test_emote_global_then_search(bot, http):
    seventv(http)
    assert await run(bot, "emote", "WAYTOODANK") == ["WAYTOODANK é um emote global do 7TV: https://7tv.app/emotes/G1"]
    # na busca, o nome igual ganha da cópia que aparece primeiro
    assert await run(bot, "emote", "catjam") == [
        "catJAM (de original, animado) não está neste canal, mas existe no 7TV: https://7tv.app/emotes/S2"
    ]
    assert http.calls[-1].json["variables"] == {"query": "catjam"}


async def test_emote_not_found(bot, http):
    seventv(http)
    http.add("7tv.io/v3/gql", {"data": {"emotes": {"items": []}}})
    assert await run(bot, "emote", "xyzqwvbn") == ["não achei nenhum emote do 7TV com esse nome"]


async def test_emote_random_from_channel(bot, http):
    seventv(http)
    reply = (await run(bot, "emote"))[0]
    assert reply.startswith("este canal tem 2 emotes do 7TV, um deles: ")


async def test_emote_channel_without_7tv(bot, http):
    seventv(http)
    http.add("7tv.io/v3/users/twitch/1", {"error": "user not found"}, status=404)
    assert await run(bot, "emote") == ["este canal não usa emotes do 7TV. Para procurar um: %emote <nome>"]
    assert await run(bot, "emote", "WAYTOODANK") == ["WAYTOODANK é um emote global do 7TV: https://7tv.app/emotes/G1"]


async def test_emote_7tv_down(bot, http):
    http.add("7tv.io", "erro", status=502)
    assert (await run(bot, "emote", "x"))[0].startswith("não consegui falar com o 7TV")


async def test_emote_channel_list_is_cached(bot, http):
    seventv(http)
    await run(bot, "emote", "TriSad")
    await run(bot, "emote", "Pepega")
    assert sum("users/twitch" in call.url for call in http.calls) == 1
