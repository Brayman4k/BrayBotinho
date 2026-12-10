# -*- coding: utf-8 -*-
"""Leitura de tempo ("2h30min") e de data ("amanhã às 10h", "25/12 18:30") do %remind.

Substitui o Wit.ai (que pedia duas chaves) para os casos comuns. Se a leitura local não
entender a mensagem e as chaves do Wit.ai estiverem no .env, o %remind ainda tenta o Wit.ai.
"""
import re
from datetime import datetime, time, timedelta, tzinfo
from typing import Optional

__all__ = ("parse_duration", "parse_datetime")

UNITS = {
    "semanas": 604800, "semana": 604800, "weeks": 604800, "week": 604800, "sem": 604800, "w": 604800,
    "dias": 86400, "dia": 86400, "days": 86400, "day": 86400, "d": 86400,
    "horas": 3600, "hora": 3600, "hours": 3600, "hour": 3600, "hrs": 3600, "hr": 3600, "h": 3600,
    "minutos": 60, "minuto": 60, "minutes": 60, "minute": 60, "mins": 60, "min": 60, "m": 60,
    "segundos": 1, "segundo": 1, "seconds": 1, "second": 1, "segs": 1, "seg": 1, "secs": 1, "sec": 1, "s": 1,
}
_unit = "|".join(sorted(UNITS, key=len, reverse=True))
# a unidade não pode continuar em outra letra ("2 hamburgueres"), mas pode vir colada no número seguinte ("1h30min")
_part = rf"(\d+(?:[.,]\d+)?)\s*({_unit})(?![a-zà-ú])"
DURATION = re.compile(rf"\s*{_part}(?:(?:\s*,\s*|\s+e\s+|\s+and\s+|\s*){_part})*", re.IGNORECASE)
PART = re.compile(_part, re.IGNORECASE)

DAY = re.compile(
    r"(?P<word>depois\s+de\s+amanh[ãa]|amanh[ãa]|hoje|tomorrow|today)"
    r"|(?P<d>\d{1,2})[/-](?P<m>\d{1,2})(?:[/-](?P<y>\d{2,4}))?",
    re.IGNORECASE,
)
CONNECTOR = re.compile(r"\s*(?:,\s*)?(?:at|às|as|aos|ao|a|@)?\s*", re.IGNORECASE)
TIME = re.compile(
    r"(?P<h>\d{1,2})(?:\s*(?::|h)\s*(?P<min>\d{2})|\s*(?:h|horas?|hrs?)\b)(?:\s*(?:min)?\b)?",
    re.IGNORECASE,
)
DEFAULT_TIME = time(9, 0)  # só a data ("25/12"): lembra às 9h


def parse_duration(text: str) -> tuple[Optional[str], Optional[int]]:
    """Lê um tempo no começo do texto: ("2h30min", 9000). Sem tempo: (None, None)."""
    match = DURATION.match(text)
    if not match or not match.group(0).strip():
        return None, None
    seconds = 0
    for number, unit in PART.findall(match.group(0)):
        seconds += float(number.replace(",", ".")) * UNITS[unit.lower()]
    return match.group(0).strip(), int(seconds)


def parse_datetime(text: str, *, now: datetime) -> tuple[Optional[str], Optional[datetime]]:
    """Lê uma data e/ou hora no começo do texto, no fuso de `now` (que deve ter tzinfo).

    Aceita "hoje", "amanhã", "depois de amanhã", "25/12", "25/12/2026", "10h", "10h30", "10:30",
    combinados ("amanhã às 10h", "25/12 18:30"). Só a hora: hoje, ou amanhã se já passou.
    """
    tz: tzinfo = now.tzinfo
    pos = 0
    date = None
    day = DAY.match(text)
    if day:
        word = (day.group("word") or "").lower()
        if word.startswith("depois"):
            date = (now + timedelta(days=2)).date()
        elif word in ("amanhã", "amanha", "tomorrow"):
            date = (now + timedelta(days=1)).date()
        elif word in ("hoje", "today"):
            date = now.date()
        else:
            year = int(day.group("y")) if day.group("y") else now.year
            if year < 100:
                year += 2000
            try:
                date = datetime(year, int(day.group("m")), int(day.group("d"))).date()
            except ValueError:
                return None, None
            if not day.group("y") and date < now.date():
                date = date.replace(year=date.year + 1)  # "25/12" já passou: ano que vem
        pos = day.end()
    clock = None
    connector = CONNECTOR.match(text, pos) if date else None
    time_match = TIME.match(text, connector.end() if connector else pos)
    if time_match:
        hour, minute = int(time_match.group("h")), int(time_match.group("min") or 0)
        if hour > 23 or minute > 59:
            return None, None
        clock = time(hour, minute)
        pos = time_match.end()
    if not date and not clock:
        return None, None
    if date and not clock:
        clock = DEFAULT_TIME
    if not date:
        date = now.date()
        if datetime.combine(date, clock, tz) <= now:
            date += timedelta(days=1)
    return text[:pos].strip(), datetime.combine(date, clock, tz)
