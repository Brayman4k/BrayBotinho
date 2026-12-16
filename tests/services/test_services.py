# -*- coding: utf-8 -*-
import pytest


async def test_color(http):
    from braybotinho.services.color import Color

    http.add("thecolorapi.com/id", {"name": {"value": "White"}})
    color = Color()
    try:
        assert await color.hex_to_name(code="#ffffff") == "White"
        assert http.calls[-1].params == {"hex": "FFFFFF"}
        for invalid in ("invalid", "#fffffz", "#11111"):
            with pytest.raises(ValueError):
                await color.hex_to_name(code=invalid)
    finally:
        await color.close()


async def test_currency(http):
    from braybotinho.services.currency import Currency

    http.add("economia.awesomeapi.com.br/json/last/USD-BRL", {"USDBRL": {"bid": "5.1234"}})
    http.add("economia.awesomeapi.com.br/json/last/XYZ-BRL", {"status": 404}, status=404)
    http.add("api.coinbase.com/v2/exchange-rates?currency=XYZ", {"error": "x"}, status=400)
    http.add("open.er-api.com/v6/latest/XYZ", {"result": "error"}, status=404)
    currency = Currency()
    try:
        assert await currency.rate(base="usd", quote="brl") == 5.1234
        with pytest.raises(ValueError):
            await currency.rate(base="xyz", quote="brl")
        with pytest.raises(ValueError):
            await currency.rate(base="u$", quote="brl")
    finally:
        await currency.close()


async def test_currency_falls_back_when_awesomeapi_refuses(http):
    from braybotinho.services.currency import Currency

    http.add("economia.awesomeapi.com.br/json/last/EUR-BRL", {"status": 429}, status=429)
    http.add("api.coinbase.com/v2/exchange-rates?currency=EUR", {"data": {"currency": "EUR", "rates": {"BRL": "6.19"}}})
    http.add("economia.awesomeapi.com.br/json/last/JPY-BRL", {"status": 429}, status=429)
    http.add("api.coinbase.com/v2/exchange-rates?currency=JPY", {"error": "x"}, status=400)
    http.add("open.er-api.com/v6/latest/JPY", {"result": "success", "rates": {"BRL": 0.0353}})
    currency = Currency()
    try:
        assert await currency.rate(base="eur", quote="brl") == 6.19
        assert currency._awesome_off_until > 0  # pula a AwesomeAPI por 10 minutos
        assert await currency.rate(base="jpy", quote="brl") == 0.0353
    finally:
        await currency.close()


async def test_math(http):
    from braybotinho.services.math import Math

    http.add("api.mathjs.org/v4", {"result": "4"})
    math = Math()
    try:
        assert await math.evaluate(expression="2 + 2", precision=1) == "4"
        assert http.calls[-1].json == {"expr": "2 + 2", "precision": 1}
    finally:
        await math.close()


async def test_dashbot(http):
    from braybotinho.services.dashbot import Dashbot

    http.add("tracker.dashbot.io/track", {})
    dashbot = Dashbot(key="chave")
    try:
        assert await dashbot.received(id=1, name="fulano", message="oi") is True
        assert http.calls[-1].params["type"] == "incoming"
        assert await dashbot.sent(id=1, name="fulano", message="olá") is True
        assert http.calls[-1].params["type"] == "outgoing" and http.calls[-1].json["text"] == "olá"
    finally:
        await dashbot.close()


async def test_discord_webhook(http):
    from braybotinho.services.discord import Discord

    assert await Discord(url="").webhook(name="x", content="y") is False  # sem URL, nem tenta
    http.add("discord.test/webhook", status=204)
    discord = Discord(url="https://discord.test/webhook")
    try:
        assert await discord.webhook(name="fulano", content="bug", avatar="https://img") is True
        assert http.calls[-1].json == {"username": "fulano", "content": "bug", "avatar_url": "https://img"}
    finally:
        await discord.close()


async def test_weather(http):
    from braybotinho.services.weather import Weather

    http.add("api.openweathermap.org/data/2.5/weather", {
        "weather": [{"description": "céu limpo", "icon": "01d"}], "main": {"temp": 30, "feels_like": 32, "humidity": 60},
        "wind": {"speed": 3}, "clouds": {"all": 0}, "name": "Rio de Janeiro", "sys": {"country": "BR"},
    })
    weather = Weather(key="chave")
    try:
        data = await weather.prediction(location="rio de janeiro")
    finally:
        await weather.close()
    assert data["name"] == "Rio de Janeiro" and data["temp"] == 30 and data["temp_feels_like"] == 32
    assert data["clouds"] == 0 and data["emoji"] and "icon" not in data


async def test_open_meteo_prefers_brazil(http):
    from braybotinho.services.open_meteo import OpenMeteo

    http.add("geocoding-api.open-meteo.com", {"results": [
        {"name": "Toledo", "country_code": "US", "population": 270000, "timezone": "America/New_York"},
        {"name": "Toledo", "country_code": "BR", "population": 140000, "timezone": "America/Sao_Paulo"},
    ]})
    meteo = OpenMeteo()
    try:
        assert (await meteo.place("toledo"))["country_code"] == "BR"
    finally:
        await meteo.close()


async def test_open_meteo_state_and_country(http):
    from braybotinho.services.open_meteo import OpenMeteo

    http.add("geocoding-api.open-meteo.com", {"results": [
        {"name": "Barbacena", "country_code": "BR", "admin1": "Minas Gerais", "population": 125000},
        {"name": "Barbacena", "country_code": "BR", "admin1": "Pará"},
    ]})
    meteo = OpenMeteo()
    try:
        for typed in ("barbacena, mg", "barbacena mg", "Barbacena - MG", "barbacena/mg"):
            assert (await meteo.place(typed))["admin1"] == "Minas Gerais", typed
        assert http.calls[-1].params["countryCode"] == "BR" and http.calls[-1].params["name"] == "barbacena"
        assert (await meteo.place("barbacena, pa"))["admin1"] == "Pará"
        # "ES" também é o Espírito Santo, mas lá não há Toledo: vale o país (Espanha)
        http.add("geocoding-api.open-meteo.com", {"results": [
            {"name": "Toledo", "country_code": "ES", "admin1": "Castela-Mancha", "population": 85000},
        ]})
        assert (await meteo.place("toledo, es"))["country_code"] == "ES"
        assert http.calls[-1].params["countryCode"] == "ES"
    finally:
        await meteo.close()


def test_flag():
    from braybotinho.services.paises import flag

    assert flag("JP") == "🇯🇵" and flag("br") == "🇧🇷" and flag("") == ""


async def test_promo_current_200(http):
    from braybotinho.services.promo import Promo

    offer = {"titulo": "SSD 1TB", "preco": "299,90", "post_url": "https://t.me/c/1/2", "canal_url": "https://t.me/canal"}
    http.add("promo.test/oferta-atual", offer)
    promo = Promo("http://promo.test/")
    try:
        assert await promo.current() == offer
        assert http.calls[-1].url == "http://promo.test/oferta-atual"
    finally:
        await promo.close()


async def test_promo_current_204_none(http):
    from braybotinho.services.promo import Promo

    http.add("promo.test/oferta-atual", "", status=204)
    promo = Promo("http://promo.test")
    try:
        assert await promo.current() is None
    finally:
        await promo.close()


async def test_promo_current_erro_de_rede_none(http):
    from braybotinho.services.promo import Promo

    http.add("promo.test/oferta-atual", {"erro": "x"}, status=500)
    promo = Promo("http://promo.test")
    try:
        assert await promo.current() is None
    finally:
        await promo.close()
