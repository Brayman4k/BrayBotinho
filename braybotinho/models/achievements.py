# -*- coding: utf-8 -*-
"""As conquistas do perfil no site. Cada uma tem um nome, que também serve de título embaixo do nick.

Uma conquista ganha fica guardada (`achievements`), porque alguns números voltam atrás: a sequência de cookies zera, a
aura cai, o casamento acaba. A conferência roda quando o perfil é aberto e, para quem usou o bot no dia, na rotina do
cogs/profile.py.
"""
from __future__ import annotations

from typing import NamedTuple

from braybotinho.ext.database import db, to_db_datetime
from braybotinho.models.mixins import utcnow
from braybotinho.models.user import UserModel


class Achievement(NamedTuple):
    key: str
    emoji: str
    name: str
    how: str
    metric: str
    target: int


ACHIEVEMENTS = (
    Achievement("comandos1", "👋", "Chegou agora", "Use o primeiro comando", "comandos", 1),
    Achievement("comandos50", "💬", "Figurinha carimbada", "Use 50 comandos", "comandos", 50),
    Achievement("comandos250", "📣", "Fã de carteirinha", "Use 250 comandos", "comandos", 250),
    Achievement("comandos1000", "👑", "Lenda do chat", "Use 1.000 comandos", "comandos", 1000),
    Achievement("cookie1", "🍪", "Primeira mordida", "Coma um cookie com %cookie", "cookies", 1),
    Achievement("cookie50", "😋", "Boca nervosa", "Coma 50 cookies", "cookies", 50),
    Achievement("cookie250", "🥠", "Come-come", "Coma 250 cookies", "cookies", 250),
    Achievement("doar10", "🎁", "Coração de cookie", "Dê 10 cookies com %gift", "doados", 10),
    Achievement("sequencia7", "🔥", "Fornada diária", "Chegue a 7 dias de sequência no %cookie", "sequencia", 7),
    Achievement("dungeon", "🗝️", "Rumo à dungeon", "Entre na dungeon com %ed", "nivel", 1),
    Achievement("nivel10", "⚔️", "Nível 10, respeita", "Chegue ao nível 10 na dungeon", "nivel", 10),
    Achievement("nivel30", "🔮", "Caminho escolhido", "Chegue ao nível 30 na dungeon", "nivel", 30),
    Achievement("nivel60", "🌟", "Divindade", "Chegue ao nível 60 na dungeon", "nivel", 60),
    Achievement("vitorias50", "🏆", "Máquina de vencer", "Vença 50 dungeons", "vitorias", 50),
    Achievement("aura10k", "✨", "Aura infinita", "Junte 10.000 de aura com %aura", "aura", 10_000),
    Achievement("aura_negativa", "📉", "Aura no vermelho", "Fique devendo 5.000 de aura", "aura_devendo", 5_000),
    Achievement("medidas", "📏", "Fita métrica", "Use %penis, %biceps, %boga e %grelo", "medidas", 4),
    Achievement("biceps50", "🦍", "Monstro da jaula", "Tenha 50cm de bíceps no %biceps", "biceps", 50),
    Achievement("chapeu", "🎩", "O Chapéu falou", "Descubra a sua casa com %chapeu", "casa", 1),
    Achievement("pet", "🐶", "Amizade animal", "Adote um pet com %petbuy", "pets", 1),
    Achievement("casamento", "💍", "De aliança no dedo", "Case com alguém usando %marry", "casamentos", 1),
    Achievement("time", "⚽", "Vestiu a camisa", "Salve o seu time com %saveteam", "time", 1),
    Achievement("avatar", "🎨", "Estilo próprio", "Personalize o avatar nesta página", "avatar", 1),
)
BY_KEY = {item.key: item for item in ACHIEVEMENTS}


def metrics(user: UserModel) -> dict[str, int]:
    from braybotinho.cogs import fandom, interact
    from braybotinho.models import profile, shop

    used = {row["kind"] for row in db.fetchall("SELECT kind FROM ranking_participants WHERE user_id = ?", (user.id,))}
    aura = db.fetchone("SELECT total FROM aura WHERE user_id = ?", (user.id,))
    total = aura["total"] if aura else 0
    return {
        # quem já tem ficha usou pelo menos um comando, mesmo antes de a contagem existir (v0.51.0)
        "comandos": max(1, profile.commands_used(user.id)),
        "cookies": user.cookies.count if user.cookies else 0,
        "doados": user.cookies.donated if user.cookies else 0,
        "sequencia": user.cookies.streak if user.cookies else 0,
        "nivel": user.dungeons.level if user.dungeons else 0,
        "vitorias": user.dungeons.wins if user.dungeons else 0,
        "aura": max(0, total),
        "aura_devendo": max(0, -total),
        "medidas": len(used & {"penis", "biceps", "boga", "grelo"}),
        "biceps": interact.biceps_size(user.name) + shop.bonus(user.id, "biceps") if "biceps" in used else 0,
        "casa": int(bool(fandom.house_of(user.id))),
        "pets": len(user.pets),
        "casamentos": len(user.weddings),
        "time": int(bool(user.settings and user.settings.team)),
        "avatar": int(profile.avatar_of(user.id) is not None),
    }


def unlocked(user_id: str) -> set[str]:
    return {row["key"] for row in db.fetchall("SELECT key FROM achievements WHERE user_id = ?", (str(user_id),))}


def sync(user: UserModel) -> tuple[set[str], dict[str, int]]:
    """Guarda as conquistas novas da pessoa e devolve (todas as que ela tem, os números de agora)."""
    numbers, have = metrics(user), unlocked(user.id)
    now = to_db_datetime(utcnow())
    for item in ACHIEVEMENTS:
        if item.key not in have and numbers[item.metric] >= item.target:
            db.execute("INSERT OR IGNORE INTO achievements (user_id, key, unlocked_on) VALUES (?, ?, ?)", (user.id, item.key, now))
            have.add(item.key)
    return have, numbers


def listing(user: UserModel) -> list[dict]:
    """Todas as conquistas, na ordem da lista, com o quanto falta nas que a pessoa ainda não tem."""
    have, numbers = sync(user)
    return [
        {"chave": item.key, "emoji": item.emoji, "nome": item.name, "como": item.how, "tem": item.key in have,
         "tenho": min(numbers[item.metric], item.target), "alvo": item.target}
        for item in ACHIEVEMENTS
    ]
