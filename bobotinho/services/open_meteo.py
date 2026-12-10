# -*- coding: utf-8 -*-
"""Clima atual pelo Open-Meteo (open-meteo.com): gratuito para uso não comercial e sem chave.

Usado pelo %wt quando não há WEATHER_KEY (OpenWeatherMap) no .env. Devolve um dicionário com
as mesmas chaves que o serviço antigo (name, country, description, temp...), então o comando
não precisa saber de onde veio a previsão.
"""
from aiohttp import ClientSession

__all__ = ("OpenMeteo",)

# Códigos WMO: (descrição, emoji de dia, emoji de noite)
WMO = {
    0: ("céu limpo", "🌞", "🌙"),
    1: ("poucas nuvens", "🌤", "🌤"),
    2: ("parcialmente nublado", "⛅", "☁️"),
    3: ("nublado", "☁️", "☁️"),
    45: ("neblina", "🌫", "🌫"),
    48: ("neblina com geada", "🌫", "🌫"),
    51: ("garoa fraca", "🌦", "🌧"),
    53: ("garoa", "🌦", "🌧"),
    55: ("garoa forte", "🌧", "🌧"),
    56: ("garoa congelante", "🌧", "🌧"),
    57: ("garoa congelante forte", "🌧", "🌧"),
    61: ("chuva fraca", "🌦", "🌧"),
    63: ("chuva", "🌧", "🌧"),
    65: ("chuva forte", "🌧", "🌧"),
    66: ("chuva congelante", "🌧", "🌧"),
    67: ("chuva congelante forte", "🌧", "🌧"),
    71: ("neve fraca", "🌨", "🌨"),
    73: ("neve", "🌨", "🌨"),
    75: ("neve forte", "❄️", "❄️"),
    77: ("grãos de neve", "🌨", "🌨"),
    80: ("pancadas de chuva fracas", "🌦", "🌧"),
    81: ("pancadas de chuva", "🌧", "🌧"),
    82: ("pancadas de chuva fortes", "⛈", "⛈"),
    85: ("pancadas de neve", "🌨", "🌨"),
    86: ("pancadas de neve fortes", "❄️", "❄️"),
    95: ("trovoadas", "⛈", "⛈"),
    96: ("trovoadas com granizo", "⛈", "⛈"),
    99: ("trovoadas com granizo forte", "⛈", "⛈"),
}


class OpenMeteo:
    def __init__(self, *, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    async def prediction(self, *, location: str) -> dict:
        """`location`: "cidade" ou "cidade, código do país" (ex.: "Recife, br")."""
        name, _, country = (part.strip() for part in location.partition(","))
        params = {"name": name, "count": 1, "language": "pt"}
        if len(country) == 2:
            params["countryCode"] = country.upper()
        async with self.session.get("https://geocoding-api.open-meteo.com/v1/search", params=params) as response:
            places = (await response.json()).get("results") or []
        if not places:
            raise LookupError(f"lugar não encontrado: {location}")
        place = places[0]
        async with self.session.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code,is_day",
                "wind_speed_unit": "ms",
                "timezone": "auto",
            },
        ) as response:
            current = (await response.json())["current"]
        description, day_emoji, night_emoji = WMO.get(current["weather_code"], ("tempo indefinido", "🌤", "🌤"))
        return {
            "name": place["name"],
            "country": place.get("country_code", ""),
            "description": description,
            "temp": round(current["temperature_2m"]),
            "temp_feels_like": round(current["apparent_temperature"]),
            "speed": round(current["wind_speed_10m"], 1),
            "humidity": current["relative_humidity_2m"],
            "emoji": day_emoji if current["is_day"] else night_emoji,
        }
