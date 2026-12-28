# -*- coding: utf-8 -*-
"""O perfil de cada pessoa no site (/perfil/<nick>) e a escolha de deixá-lo privado.

Só entra aqui o que os comandos já mostram no chat. Cidade salva, mensagens, canais em que a pessoa fala, lembretes,
Pix e sugestões ficam de fora de propósito, até para o dono do perfil.
"""
from __future__ import annotations

from typing import Optional

from braybotinho.ext.database import db, to_db_datetime
from braybotinho.models.mixins import utcnow
from braybotinho.models.user import UserModel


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


def profile_data(user_id: str) -> Optional[dict]:
    """O que aparece no perfil, com as mesmas contas do chat. O que a pessoa ainda não tem vem como None."""
    # os cogs só são importados aqui: eles dependem do bot, que depende dos modelos
    from braybotinho.cogs import dungeon, fandom, interact, pets, zoeira
    from braybotinho.models import shop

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
    d = user.dungeons
    partners = []
    for wedding in user.weddings:
        if wedding.divorced:
            continue
        partner = UserModel.get_or_none(wedding.user_id)
        # o nome de quem deixou o perfil privado não aparece no perfil do par
        visible = partner is not None and not is_private(partner.id)
        partners.append({"nome": partner.name if visible else None, "desde": wedding.created_on.date().isoformat()})
    return {
        "badge": (user.settings.badge if user.settings else None) or "",
        "desde": user.created_on.date().isoformat(),
        "medidas": measures,
        "aura": {"saldo": aura["total"], "hoje": aura["last_points"] if aura["last_day"] == zoeira.today() else None} if aura else None,
        "cookies": {"guardados": user.cookies.stocked, "comidos": user.cookies.count, "doados": user.cookies.donated,
                    "recebidos": user.cookies.received, "sequencia": user.cookies.streak} if user.cookies else None,
        "dungeon": {"classe": dungeon.CLASSES[d._class][min(d.level, 60) // 10], "nivel": d.level, "xp": d.experience,
                    "vitorias": d.wins, "derrotas": d.defeats} if d and d._class else None,
        "pets": [{"nome": str(pet), "emoji": pets.PETS.get(pet.specie, {}).get("emoji", "")} for pet in user.pets],
        "casamentos": partners,
        "casa": fandom.house_name(house) if house else None,
        "comandos": commands_used(user.id),
    }
