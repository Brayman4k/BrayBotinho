# -*- coding: utf-8 -*-
from types import SimpleNamespace as NS

from tests.conftest import run


async def test_casa_shows_someone_elses_house(bot, monkeypatch):
    from braybotinho.cogs.fandom import save_house
    from braybotinho.models.user import UserModel

    UserModel.get_or_create("500", name="fulano")

    async def fetch_user(name=None, id=None):
        return {"fulano": NS(id=500, name="fulano"), "ciclano": NS(id=501, name="ciclano")}.get(name)

    monkeypatch.setattr(bot, "fetch_user", fetch_user)
    save_house("500", "Slytherin", "canal")
    assert await run(bot, "casa", option="@Fulano", author="beltrano", author_id="300") == ["@fulano é da Sonserina 🐍"]
    assert (await run(bot, "casa", option="ciclano"))[0].startswith("@ciclano ainda não passou pelo Chapéu Seletor")
    assert (await run(bot, "casa", option="ninguem_aqui"))[0] == "não achei ninguém chamado @ninguem_aqui na Twitch"
    # sozinho, continua mostrando as casas do canal
    assert (await run(bot, "casa", channel="canal"))[0].startswith("casas do canal:")


async def test_casa_eu(bot):
    from braybotinho.cogs.fandom import save_house
    from braybotinho.models.user import UserModel

    UserModel.get_or_create("777", name="fulano")
    save_house("777", "Hufflepuff", "canal")
    assert await run(bot, "casa", option="eu", author_id="777") == ["você é da Lufa-Lufa 🦡"]
