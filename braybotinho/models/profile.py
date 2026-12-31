# -*- coding: utf-8 -*-
"""O perfil de cada pessoa no site (/perfil/<nick>) e a escolha de deixá-lo privado.

Só entra aqui o que os comandos já mostram no chat. Cidade salva, mensagens, canais em que a pessoa fala, lembretes,
Pix e sugestões ficam de fora de propósito, até para o dono do perfil.
"""
from __future__ import annotations

import json
import time
from typing import Optional

from braybotinho.ext.database import db, to_db_datetime
from braybotinho.models.mixins import utcnow
from braybotinho.models.user import UserModel


# quantas opções tem cada parte do avatar; os desenhos estão em site/avatar.js, na mesma ordem
AVATAR_OPTIONS = {"pele": 6, "cabelo": 7, "cor_cabelo": 8, "olhos": 5, "rosto": 6, "cabeca": 5, "roupa": 8, "fundo": 6}


def valid_avatar(choice) -> bool:
    return (isinstance(choice, dict) and choice.keys() == AVATAR_OPTIONS.keys()
            and all(type(choice[part]) is int and 0 <= choice[part] < total for part, total in AVATAR_OPTIONS.items()))


def save_choice(user_id: str, field: str, value: Optional[str]) -> None:
    """Guarda uma escolha da página do perfil: "avatar", "valorant", "valorant_smurf", "dbd_steam_id" ou "title"."""
    if field not in ("title", "avatar", "valorant", "valorant_smurf", "dbd_steam_id"):
        raise ValueError(field)
    db.execute(
        f"INSERT INTO profile_choices (user_id, {field}, updated_on) VALUES (?, ?, ?) "
        f"ON CONFLICT(user_id) DO UPDATE SET {field} = excluded.{field}, updated_on = excluded.updated_on",
        (str(user_id), value, to_db_datetime(utcnow())),
    )


def avatar_of(user_id: str) -> Optional[dict]:
    """O avatar que a pessoa montou (None se ainda não montou: o site desenha um a partir do nick)."""
    row = db.fetchone("SELECT avatar FROM profile_choices WHERE user_id = ?", (str(user_id),))
    choice = json.loads(row["avatar"]) if row and row["avatar"] else None
    return choice if valid_avatar(choice) else None


def accounts(user_id: str) -> dict:
    """{"time", "valorant", "smurf", "dbd"}: o que a pessoa salvou, ou a conta que já está no canal dela
    (%setvalorant, %setvalorantsmurf, %setdbd)."""
    user_id = str(user_id)
    row = db.fetchone("SELECT valorant, valorant_smurf, dbd_steam_id FROM profile_choices WHERE user_id = ?", (user_id,))
    channel = db.fetchone("SELECT valorant_id, valorant_smurf_id, dbd_steam_id FROM channels WHERE id = ?", (user_id,))
    team = db.fetchone("SELECT team FROM user_settings WHERE user_id = ?", (user_id,))

    def pick(choice: str, saved: str) -> str:
        if row and row[choice] is not None:
            return row[choice]
        return (channel[saved] if channel else "") or ""

    return {"time": (team["team"] if team else "") or "", "valorant": pick("valorant", "valorant_id"),
            "smurf": pick("valorant_smurf", "valorant_smurf_id"), "dbd": pick("dbd_steam_id", "dbd_steam_id")}


def set_private(user_id: str, private: bool) -> None:
    db.execute(
        "INSERT INTO profile_privacy (user_id, private, updated_on) VALUES (?, ?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET private = excluded.private, updated_on = excluded.updated_on",
        (str(user_id), int(private), to_db_datetime(utcnow())),
    )


def is_private(user_id: str) -> bool:
    """A escolha da pessoa. Quem nunca escolheu tem o perfil aberto, menos quem usou %unmention."""
    row = db.fetchone("SELECT private FROM profile_privacy WHERE user_id = ?", (str(user_id),))
    if row:
        return bool(row["private"])
    row = db.fetchone("SELECT unmention FROM user_settings WHERE user_id = ?", (str(user_id),))
    return bool(row and row["unmention"])


def find(name: str) -> Optional[tuple[str, str]]:
    """(id, nome) de quem já usou o bot na Twitch. Se um nick trocou de dono, vale quem o usou por último."""
    row = db.fetchone(
        "SELECT id, name FROM users WHERE name = ? AND id NOT LIKE 'kick:%' ORDER BY updated_on DESC LIMIT 1",
        (name.lower(),),
    )
    return (row["id"], row["name"]) if row else None


def commands_used(user_id: str) -> int:
    row = db.fetchone("SELECT COALESCE(SUM(count), 0) AS total FROM fan_uses WHERE user_id = ?", (str(user_id),))
    return row["total"]


def fan_position(user_id: str, total: int) -> Optional[int]:
    """O lugar da pessoa entre quem mais usou o bot, em todos os canais (None se nunca usou)."""
    if not total:
        return None
    row = db.fetchone(
        "SELECT COUNT(*) AS n FROM (SELECT user_id FROM fan_uses WHERE user_id <> ? GROUP BY user_id HAVING SUM(count) > ?)",
        (str(user_id), total),
    )
    return row["n"] + 1


def title_of(user_id: str) -> str:
    """A chave da conquista escolhida como título ("" se nenhuma)."""
    row = db.fetchone("SELECT title FROM profile_choices WHERE user_id = ?", (str(user_id),))
    return (row["title"] if row else "") or ""


RANKING_SECONDS = 300  # os rankings do site também são refeitos de tempos em tempos
_rankings: tuple[float, dict[str, list[str]]] = (0.0, {})


def rankings() -> dict[str, list[str]]:
    """Os nomes de cada ranking geral, em ordem, com as mesmas contas das páginas /ranking do site."""
    global _rankings
    from braybotinho.cogs import interact
    from braybotinho.cogs.zoeira import aura_ranking
    from braybotinho.ext.config import config

    until, saved = _rankings
    if time.monotonic() < until:
        return saved
    everyone = 10**9
    result = {
        "cookies": [name for name, _ in UserModel.top_cookies(everyone, "count")],
        "dungeon": [row[0] for row in UserModel.top_dungeons(everyone, "level")],
        "aura": [name for name, _ in aura_ranking(limit=everyone)],
    }
    for kind, measure in (("penis", interact.penis_length), ("biceps", interact.biceps_size),
                          ("boga", interact.boga_diameter), ("grelo", interact.grelo_length)):
        if kind in interact.BASE_MEASURES:
            measure = interact.with_bonuses(kind, measure)
        result[kind] = sorted(UserModel.ranking_names(kind), key=lambda name: (-measure(name), name))
    bot = db.fetchone("SELECT name FROM users WHERE id = ?", (str(config.bot_id),))
    if bot:  # o próprio bot não compete
        result = {kind: [name for name in names if name != bot["name"]] for kind, names in result.items()}
    _rankings = (time.monotonic() + RANKING_SECONDS, result)
    return result


def positions(name: str) -> dict:
    """{"cookies": {"lugar": 3, "de": 35}, ...}; None nos rankings em que a pessoa não está."""
    return {kind: {"lugar": names.index(name) + 1, "de": len(names)} if name in names else None for kind, names in rankings().items()}


def level_xp(level: int) -> int:
    """O XP que é preciso passar para sair desse nível (a mesma conta do %ed)."""
    return 100 * level + 25 * sum(range(1, level + 1))


def dungeon_data(d) -> Optional[dict]:
    from braybotinho.cogs.dungeon import CLASSES

    if not d or not d._class:
        return None
    stage = min(d.level, 60) // 10
    following = []
    if stage < 6:
        # quem ainda não escolheu o ramo (nível 30) pode virar uma coisa ou outra
        branches = [d._class] if d.sub_class else [f"{d.main_class}1", f"{d.main_class}2"]
        following = list(dict.fromkeys(CLASSES[branch][stage + 1] for branch in branches))
    return {
        "codigo": d._class, "fase": stage, "classe": CLASSES[d._class][stage], "nivel": d.level, "xp": d.experience,
        "xp_inicio": level_xp(d.level - 1) if d.level > 1 else 0, "xp_fim": level_xp(d.level),
        "proxima": {"classe": " ou ".join(following), "nivel": (stage + 1) * 10} if following else None,
        "vitorias": d.wins, "derrotas": d.defeats,
    }


def profile_data(user_id: str) -> Optional[dict]:
    """O que aparece no perfil, com as mesmas contas do chat. O que a pessoa ainda não tem vem como None."""
    # os cogs só são importados aqui: eles dependem do bot, que depende dos modelos
    from braybotinho.cogs import fandom, interact, pets, zoeira
    from braybotinho.ext.usage import usage
    from braybotinho.models import achievements, profile_history, shop

    user = UserModel.get_or_none(user_id)
    if not user:
        return None
    used = {row["kind"] for row in db.fetchall("SELECT kind FROM ranking_participants WHERE user_id = ?", (user.id,))}
    measures = {}
    for kind, measure, describe in (
        ("penis", interact.penis_length, interact.penis_emoji),
        ("biceps", interact.biceps_size, interact.biceps_rank),
        ("boga", interact.boga_diameter, interact.boga_rank),
        ("grelo", interact.grelo_length, interact.grelo_rank),
    ):
        if kind in used:
            extra = shop.bonus(user.id, kind)
            size = measure(user.name) + extra
            measures[kind] = {"cm": size, "loja": extra, "titulo": describe(size)}
        else:
            measures[kind] = None

    aura = db.fetchone("SELECT total, last_day, last_points FROM aura WHERE user_id = ?", (user.id,))
    house = fandom.house_of(user.id)
    total = commands_used(user.id)
    color, emoji, _ = fandom.saber_color(user.name)
    partners = []
    for wedding in user.weddings:
        if wedding.divorced:
            continue
        partner = UserModel.get_or_none(wedding.user_id)
        # o nome de quem deixou o perfil privado não aparece no perfil do par
        visible = partner is not None and not is_private(partner.id)
        partners.append({"nome": partner.name if visible else None, "desde": wedding.created_on.date().isoformat()})
    earned = achievements.listing(user)
    title = title_of(user.id)
    return {
        "titulo": next((item["nome"] for item in earned if item["chave"] == title and item["tem"]), ""),
        "conquistas": earned,
        "rankings": positions(user.name),
        "historia": profile_history.series(user.id, usage.today()),
        "badge": (user.settings.badge if user.settings else None) or "",
        "desde": user.created_on.date().isoformat(),
        "medidas": measures,
        "aura": {"saldo": aura["total"], "hoje": aura["last_points"] if aura["last_day"] == zoeira.aura_day() else None} if aura else None,
        "cookies": {"guardados": user.cookies.stocked, "comidos": user.cookies.count, "doados": user.cookies.donated,
                    "recebidos": user.cookies.received, "sequencia": user.cookies.streak} if user.cookies else None,
        "dungeon": dungeon_data(user.dungeons),
        "avatar": avatar_of(user.id),
        "pets": [{"nome": str(pet), "emoji": pets.PETS.get(pet.specie, {}).get("emoji", "")} for pet in user.pets],
        "casamentos": partners,
        "casa": fandom.house_name(house) if house else None,
        "sabre": f"{color} {emoji}",
        "cores": list(user.settings.colors or []) if user.settings else [],
        "comandos": total,
        "lugar": fan_position(user.id, total),
    }
