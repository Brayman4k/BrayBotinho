# -*- coding: utf-8 -*-
"""Fase da lua calculada localmente (sem API), pela lua nova de referência de 6/1/2000 e o mês sinódico médio.
A precisão é de algumas horas, o suficiente para o chat."""
from datetime import datetime, timezone
from math import cos, pi

SYNODIC_MONTH = 29.530588853  # dias
REFERENCE_NEW_MOON = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)

# (até qual idade da lua, em dias, nome, emoji)
PHASES = [
    (1.85, "lua nova", "🌑"),
    (5.54, "lua crescente (começando)", "🌒"),
    (9.23, "quarto crescente", "🌓"),
    (12.92, "crescente gibosa", "🌔"),
    (16.61, "lua cheia", "🌕"),
    (20.30, "minguante gibosa", "🌖"),
    (23.99, "quarto minguante", "🌗"),
    (27.68, "lua minguante (terminando)", "🌘"),
    (SYNODIC_MONTH, "lua nova", "🌑"),
]


def moon(when: datetime) -> dict:
    """{"age": dias desde a lua nova, "phase", "emoji", "illumination" (%), "to_full", "to_new" (dias)}."""
    age = ((when - REFERENCE_NEW_MOON).total_seconds() / 86400) % SYNODIC_MONTH
    phase, emoji = next((name, icon) for limit, name, icon in PHASES if age < limit)
    illumination = round((1 - cos(2 * pi * age / SYNODIC_MONTH)) / 2 * 100)
    full_age = SYNODIC_MONTH / 2
    to_full = (full_age - age) % SYNODIC_MONTH
    to_new = (SYNODIC_MONTH - age) % SYNODIC_MONTH
    return {"age": age, "phase": phase, "emoji": emoji, "illumination": illumination, "to_full": to_full, "to_new": to_new}
