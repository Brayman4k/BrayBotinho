# -*- coding: utf-8 -*-
"""Clima atual pelo Open-Meteo (open-meteo.com): gratuito para uso não comercial e sem chave.

Usado pelo %wt quando não há WEATHER_KEY (OpenWeatherMap) no .env. Devolve um dicionário com
as mesmas chaves que o serviço antigo (name, country, description, temp...), então o comando
não precisa saber de onde veio a previsão.
"""
import re
import unicodedata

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


# nomes em português que o buscador não reconhece
ALIASES = {
    "nova york": "New York",
    "nova iorque": "New York",
    "nyc": "New York",
    "moscou": "Moscow",
    "pequim": "Beijing",
    "xangai": "Shanghai",
}
PREFERRED_COUNTRY = "BR"
# siglas dos estados, para "%wt barbacena, mg" / "%wt barbacena mg" (o buscador devolve o nome em admin1)
UFS = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia", "CE": "Ceará",
    "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso",
    "MS": "Mato Grosso do Sul", "MG": "Minas Gerais", "PA": "Pará", "PB": "Paraíba", "PR": "Paraná",
    "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
    "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina", "SP": "São Paulo",
    "SE": "Sergipe", "TO": "Tocantins",
}
# "cidade, XX", "cidade XX", "cidade - XX", "cidade/XX"
TRAILING_CODE = re.compile(r"^(?P<name>.+?)\s*(?P<sep>[,/-]|\s)\s*(?P<code>[A-Za-z]{2})$")
# uma cidade brasileira ganha se tiver pelo menos 10% da população da primeira opção
PREFERRED_SHARE = 0.1


def normalize(name: str) -> str:
    return unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower().strip()


def pick_place(query: str, places: list[dict]) -> dict:
    """Escolhe entre os resultados do buscador, que já vêm ordenados por relevância.

    - Pula lugarejos sem população conhecida quando há uma cidade de verdade na lista.
    - Prefere uma cidade brasileira de nome igual ao pesquisado: "Toledo" fica com Toledo (PR)
      em vez de Toledo (EUA), mas "Porto" não vira "Porto Velho".
    """
    first = next((place for place in places if place.get("population")), places[0])
    top = first.get("population") or 0
    for place in places:
        if (
            place.get("country_code") == PREFERRED_COUNTRY
            and normalize(place["name"]) == normalize(query)
            and (place.get("population") or 0) >= top * PREFERRED_SHARE
        ):
            return place
    return first


class OpenMeteo:
    def __init__(self, *, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    async def search(self, name: str, country: str = "") -> list[dict]:
        params = {"name": ALIASES.get(name.lower(), name), "count": 10, "language": "pt"}
        if country:
            params["countryCode"] = country.upper()
        async with self.session.get("https://geocoding-api.open-meteo.com/v1/search", params=params) as response:
            return (await response.json()).get("results") or []

    async def place(self, location: str) -> dict:
        """Lugar do buscador (name, country, country_code, timezone, latitude...). LookupError se não achar.

        `location`: "cidade" (no mundo todo, preferindo o Brasil), "cidade, UF" ou "cidade UF" (estado do
        Brasil, como no %previsao) ou "cidade, código do país" (ex.: "Toledo, es" quando não há Toledo no ES)."""
        location = location.strip()
        match = TRAILING_CODE.match(location)
        if match:
            name, code, comma = match["name"].strip(), match["code"].upper(), match["sep"] == ","
            if code in UFS:
                state = normalize(UFS[code])
                found = [p for p in await self.search(name, "BR") if normalize(p.get("admin1", "")) == state]
                if found:
                    return pick_place(name, found)
            if comma:
                places = await self.search(name, code)
                if places:
                    return pick_place(name, places)
                raise LookupError(f"lugar não encontrado: {location}")
        name = location.partition(",")[0].strip() or location
        places = await self.search(name)
        if not places and match:
            places = await self.search(match["name"].strip())
        if not places:
            raise LookupError(f"lugar não encontrado: {location}")
        return pick_place(name, places)

    async def prediction(self, *, location: str) -> dict:
        """Clima atual do lugar (veja `place` para o formato de `location`)."""
        place = await self.place(location)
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
