# -*- coding: utf-8 -*-
"""Loja de itens do Fortnite pelo fortnite-api.com, gratuito, sem chave e em português."""
import hashlib

from aiohttp import ClientSession

from braybotinho.utils.convert import str_to_ascii

__all__ = ("Fortnite", "simplify", "vbucks")

URL = "https://fortnite-api.com/v2/shop"

# tipo do item (displayValue em português) -> filtro da página e do comando
KINDS = {"outfit": "skins", "emote": "gestos", "backpack": "acessórios", "pickaxe": "picaretas", "glider": "planadores"}


# raridade -> posição na ordenação (as séries, como Ícones e Lendas dos Jogos, vêm acima de lendário)
RARITY_ORDER = {"common": 1, "uncommon": 2, "rare": 3, "epic": 4, "legendary": 5, "mythic": 7, "exotic": 8, "transcendent": 9}
SERIES_ORDER = 6


def vbucks(price: int) -> str:
    return f"{price:,}".replace(",", ".") + " V-Bucks"


def simplify(entry: dict) -> dict:
    """Uma oferta da loja no formato curto do bot e do site."""
    items, tracks = entry.get("brItems") or [], entry.get("tracks") or []
    cars, instruments = entry.get("cars") or [], entry.get("instruments") or []
    bundle = entry.get("bundle") or {}
    if bundle:
        name, kind, group = bundle.get("name", "?"), "Pacote", "pacotes"
    elif items:
        first = items[0]
        name, kind = first.get("name", "?"), (first.get("type") or {}).get("displayValue", "Item")
        group = KINDS.get((first.get("type") or {}).get("value"), "outros")
    elif tracks:
        name, kind, group = f"{tracks[0].get('title', '?')} ({tracks[0].get('artist', '?')})", "Música", "músicas"
    elif cars:
        name, kind, group = cars[0].get("name", "?"), "Carro", "carros"
    elif instruments:
        name, kind, group = instruments[0].get("name", "?"), "Instrumento", "instrumentos"
    else:
        name, kind, group = "?", "Item", "outros"

    image = ""
    renders = (entry.get("newDisplayAsset") or {}).get("renderImages") or []
    if renders:
        image = renders[0].get("image", "")
    elif bundle.get("image"):
        image = bundle["image"]
    elif items:
        images = items[0].get("images") or {}
        image = images.get("featured") or images.get("icon") or ""
    elif tracks:
        image = tracks[0].get("albumArt", "")
    elif cars or instruments:
        images = (cars or instruments)[0].get("images") or {}
        image = images.get("large") or images.get("small") or ""

    # raridade e data de lançamento no jogo: num pacote, vale o item mais raro e o mais novo
    rarity_name, rarity_order, added = "", 0, ""
    for thing in [*items, *cars, *instruments, *tracks]:
        rarity = thing.get("rarity") or {}
        order = RARITY_ORDER.get(rarity.get("value"), SERIES_ORDER if rarity.get("value") else 0)
        if order > rarity_order:
            rarity_name, rarity_order = rarity.get("displayValue", ""), order
        added = max(added, (thing.get("added") or "")[:10])

    # identificação que não muda quando o item volta à loja (o "já tenho" do site guarda essa): os ids
    # dos cosméticos de dentro, que são fixos; num pacote, um resumo deles
    ids = sorted(str(thing.get("id")) for thing in [*items, *cars, *instruments, *tracks] if thing.get("id"))
    if len(ids) == 1:
        key = ids[0]
    elif ids:
        key = "pacote:" + hashlib.sha1("+".join(ids).encode()).hexdigest()[:12]
    else:
        key = entry.get("offerId", "") or name.strip()

    return {
        "id": key,
        "nome": name.strip(),
        "raridade": rarity_name,
        "raridade_ordem": rarity_order,
        "lancado": added,
        "tipo": kind,
        "grupo": group,
        # grupos extras para os filtros do site: um pacote com carro aparece também em "Carros"
        "grupos": ["carros"] if group == "pacotes" and cars else [],
        "secao": ((entry.get("layout") or {}).get("name") or "Outros").strip(),
        "preco": entry.get("finalPrice", 0),
        "preco_normal": entry.get("regularPrice", 0),
        "entrou": (entry.get("inDate") or "")[:10],
        "sai": (entry.get("outDate") or "")[:10],
        "imagem": image,
        "ordem": entry.get("sortPriority", 0),
    }


class Fortnite:
    def __init__(self, session: ClientSession = None) -> None:
        self.session = session or ClientSession(raise_for_status=True)

    async def close(self) -> None:
        await self.session.close()

    async def shop(self) -> tuple[str, list[dict]]:
        """(data da loja "AAAA-MM-DD", ofertas simplificadas), sem repetir o mesmo nome."""
        async with self.session.get(URL, params={"language": "pt-BR"}) as response:
            data = (await response.json(content_type=None)).get("data") or {}
        offers, seen = [], set()
        for entry in data.get("entries") or []:
            offer = simplify(entry)
            key = str_to_ascii(offer["nome"]).lower()
            if key in seen:
                continue
            seen.add(key)
            offers.append(offer)
        return (data.get("date") or "")[:10], offers
