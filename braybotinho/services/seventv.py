# -*- coding: utf-8 -*-
"""Emotes do 7TV (7tv.io), gratuito e sem chave.

A busca geral do 7TV traz muitas cópias de um mesmo emote, então o %emote procura nesta ordem:
1. nos emotes do canal (o conjunto que o streamer ativou no 7TV);
2. nos emotes globais do 7TV;
3. na busca geral, preferindo o nome exato.
"""
import time
from typing import Optional

from aiohttp import ClientResponseError, ClientSession

__all__ = ("SevenTV", "emote_url", "pick")

API = "https://7tv.io/v3"
SEARCH = """query($query: String!) {
  emotes(query: $query, limit: 20) { items { id name animated owner { display_name } } }
}"""


def emote_url(emote: dict) -> str:
    return f"https://7tv.app/emotes/{emote['id']}"


def pick(emotes: list[dict], name: str) -> Optional[dict]:
    """O emote com o nome exato; se não houver, o primeiro com o nome igual sem contar maiúsculas."""
    for emote in emotes:
        if emote["name"] == name:
            return emote
    lower = name.lower()
    for emote in emotes:
        if emote["name"].lower() == lower:
            return emote
    return None


def simplify(emote: dict) -> dict:
    """Os conjuntos de emotes guardam o dono e se é animado dentro de "data"; a busca, direto no emote."""
    data = emote.get("data") or emote
    owner = (data.get("owner") or {}).get("display_name") or ""
    return {"id": emote["id"], "name": emote["name"], "animated": bool(data.get("animated")), "owner": owner}


class SevenTV:
    CACHE_SECONDS = 600

    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True, headers={"User-Agent": "BrayBotinho/1.0"})
        self.cache: dict[str, tuple[float, list[dict]]] = {}

    async def close(self) -> None:
        await self.session.close()

    async def cached(self, key: str, fetch) -> list[dict]:
        hit = self.cache.get(key)
        if hit and time.monotonic() - hit[0] < self.CACHE_SECONDS:
            return hit[1]
        value = await fetch()
        self.cache[key] = (time.monotonic(), value)
        return value

    async def channel_emotes(self, twitch_id: str) -> list[dict]:
        """Emotes ativos no canal. Lista vazia se o canal não usa o 7TV."""
        async def fetch() -> list[dict]:
            try:
                async with self.session.get(f"{API}/users/twitch/{twitch_id}") as response:
                    data = await response.json(content_type=None)
            except ClientResponseError as error:
                if error.status == 404:
                    return []
                raise
            return [simplify(emote) for emote in ((data.get("emote_set") or {}).get("emotes") or [])]

        return await self.cached(f"channel:{twitch_id}", fetch)

    async def global_emotes(self) -> list[dict]:
        async def fetch() -> list[dict]:
            async with self.session.get(f"{API}/emote-sets/global") as response:
                data = await response.json(content_type=None)
            return [simplify(emote) for emote in (data.get("emotes") or [])]

        return await self.cached("global", fetch)

    async def search(self, name: str) -> list[dict]:
        async with self.session.post(f"{API}/gql", json={"query": SEARCH, "variables": {"query": name}}) as response:
            data = await response.json(content_type=None)
        items = (((data.get("data") or {}).get("emotes") or {}).get("items")) or []
        return [simplify(emote) for emote in items]
