# -*- coding: utf-8 -*-
"""Preço de jogos na Steam em reais, pela API pública da loja (sem chave)."""
from typing import Optional

from aiohttp import ClientSession

__all__ = ("Steam",)


class Steam:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    async def search(self, term: str) -> Optional[dict]:
        """Primeiro jogo encontrado: {"id", "name", "price"} (price None se for grátis ou não estiver à venda)."""
        params = {"term": term, "cc": "br", "l": "portuguese"}
        async with self.session.get("https://store.steampowered.com/api/storesearch/", params=params) as response:
            data = await response.json(content_type=None)
        items = [item for item in data.get("items") or [] if item.get("type") == "app"]
        if not items:
            return None
        wanted = term.strip().lower()
        item = next((item for item in items if item["name"].lower() == wanted), items[0])
        return {"id": item["id"], "name": item["name"], "price": await self.price(item["id"])}

    async def price(self, app_id: int) -> Optional[dict]:
        """price_overview da Steam ({"final_formatted", "discount_percent", ...}), {"free": True} ou None."""
        for filters in ("price_overview", None):  # sem preço: pede os detalhes completos para saber se é grátis
            params = {"appids": app_id, "cc": "br", "l": "portuguese"}
            if filters:
                params["filters"] = filters
            async with self.session.get("https://store.steampowered.com/api/appdetails", params=params) as response:
                data = await response.json(content_type=None)
            details = (data.get(str(app_id)) or {}).get("data") or {}
            if not isinstance(details, dict):
                details = {}
            if details.get("price_overview"):
                return details["price_overview"]
            if details.get("is_free"):
                return {"free": True}
        return None
