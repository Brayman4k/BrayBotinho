# -*- coding: utf-8 -*-
"""Línguas por canal (v0.55.0). O primeiro teste falha quando um tr("...") novo fica sem tradução."""
import string
from datetime import datetime, timedelta
from types import SimpleNamespace as NS

import pytest
from twitchio.ext.commands import MissingRequiredArgument

from braybotinho.cogs.interact import BOATOS
from braybotinho.cogs.rand import JOKENPO, PREDICTIONS
from braybotinho.ext.i18n import LANGUAGES, catalog, current_language, data_file, language, ordinal, parse_language, tr
from braybotinho.models.channel import ChannelModel
from braybotinho.utils import time

from .conftest import run
from .i18n_scan import literal_calls

OTHERS = [code for code in LANGUAGES if code != "pt"]
# comandos que já respondem em todas as línguas: a ajuda deles também precisa estar traduzida
CORE = (
    "chance choice killer coin randomjoke jokenpo magicball randomcolor randomnumber randomsadcat gato roll "
    "botinfo fas bug help join apoiar invite ping rejoin leave site suggest uptime "
    "cookie cookiecount gift slotmachine fornada stock top enable disable start stop idioma addcmd editcmd delcmd "
    "fight hug kiss love hate boatos tinder pat "
    "pet petbuy petlist petname petpat petsell pescar"
).split()


def fields(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


@pytest.mark.parametrize("code", OTHERS)
def test_every_text_is_translated(code):
    texts = catalog(code)
    calls = literal_calls()
    assert not [text for text in calls if text not in texts]
    for text, values in calls.items():
        if values:  # um {valor} que o código não passa quebraria a resposta
            assert fields(texts[text]) <= values, text
    words = [*PREDICTIONS, *JOKENPO.values(), time.YEAR, time.DAY, time.HOUR, time.MINUTE, time.SECOND]
    assert not [word for word in words if word not in texts]


@pytest.mark.parametrize("code", OTHERS)
def test_help_of_core_commands_is_translated(bot, code):
    texts = catalog(code)
    for name in CORE:
        command = bot.get_command(name)
        for text in (command.description, getattr(command, "usage", None)):
            assert not text or text in texts, f"{name}: {text}"
    titles = {(c.__doc__ or "").strip().splitlines()[0] for c in bot._components.values()}
    assert not [title for title in titles if not title.startswith("_") and title not in texts]


@pytest.mark.parametrize("code", OTHERS)
def test_content_files(code):
    with language(code):
        for name in ("jokes.txt", "cookies.txt"):
            assert f"/{code}/" in data_file(name)
            with open(data_file(name), encoding="utf-8") as file:
                lines = file.read().splitlines()
            assert len(lines) >= 50 and all(line.strip() for line in lines) and len(set(lines)) == len(lines)
        assert data_file("killers.txt") == "braybotinho/data/killers.txt"  # sem versão: usa o de sempre
    assert all(fact.startswith("@{nome} ") for fact in BOATOS[code]["fatos"])
    longest = sum(max(map(len, BOATOS[code][part])) for part in ("fontes", "fatos", "finais"))
    assert longest + 25 < 500


def test_tr_and_helpers():
    assert tr("você rolou {total} 🎲", total=3) == "você rolou 3 🎲"
    with language("en"):
        assert tr("você rolou {total} 🎲", total=3) == "you rolled 3 🎲"
        assert tr("texto sem tradução") == "texto sem tradução"
        assert [ordinal(n) for n in (1, 2, 3, 4, 11, 21, 112)] == ["1st", "2nd", "3rd", "4th", "11th", "21st", "112th"]
        past = datetime(2026, 1, 1)
        ago = time.timeago(past, now=past + timedelta(days=2, hours=1))
        assert ago.humanize(translate=True) == "2 days 1 hour" and ago.humanize() == "2 dias 1 hora"
    assert current_language() == "pt" and ordinal(1) == "1º"
    assert parse_language("Inglês") == "en" and parse_language("PT-BR") == "pt" and parse_language("klingon") is None


async def test_commands_in_english(bot):
    with language("en"):
        assert (await run(bot, "coin"))[0].startswith("you flipped a coin")
        assert (await run(bot, "rps", "rock"))[0].startswith("I chose ")
        assert (await run(bot, "rps", "lizard")) == ["usage: %rps <rock|paper|scissors>"]
        assert (await run(bot, "choice", content="ham or eggs"))[0] in ("I choose: ham", "I choose: eggs")
        assert (await run(bot, "hug", "ana")) == ["you hugged @ana 🤗"]
        assert "roll some dice" in (await run(bot, "help", content="roll"))[0]
        assert (await run(bot, "help", content="games"))[0].startswith("Games: ")
        replies = [(await run(bot, "sm", user=True, author_id="7001"))[0] for _ in range(2)]
        assert "daily cookie" in replies[0] and replies[1].startswith("you already used your daily cookie")
    assert (await run(bot, "hug", "ana")) == ["você abraçou @ana 🤗"]


async def test_language_command_saves_the_channel(bot):
    bot.channels["canal"] = ChannelModel.create("1", name="canal")
    with language("pt"):
        assert "português" in (await run(bot, "idioma", mod=True))[0]
        assert "não falo" in (await run(bot, "idioma", name="klingon", mod=True))[0]
        assert (await run(bot, "idioma", name="english", mod=True))[0].startswith("done, I'll speak English")
    assert ChannelModel.get("1").language == "en"
    with language("en"):
        assert (await run(bot, "language", name="pt", mod=True))[0].startswith("pronto, agora eu respondo em português")
    assert ChannelModel.get("1").language == "pt"


async def test_language_follows_the_channel(bot):
    bot.channels["gringo"] = ChannelModel(id="77", name="gringo", language="en")
    with language("pt"):
        bot.use_channel_language("gringo")
        assert current_language() == "en"
        replies = []

        async def reply(content):
            replies.append(content)

        ctx = NS(channel=NS(name="gringo"), command=bot.get_command("hug"), reply=reply, prefix="%")
        await bot.event_command_error(NS(context=ctx, exception=MissingRequiredArgument(param=NS(name="name"))))
        assert replies == ["usage: %hug <username>"]
        bot.use_channel_language("desconhecido")
        assert current_language() == "pt"
