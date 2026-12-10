# -*- coding: utf-8 -*-
from dataclasses import dataclass, field
from datetime import datetime


def utcnow() -> datetime:
    return datetime.utcnow()


@dataclass(eq=False, kw_only=True)
class DateTimeMixin:
    # Antes cada data ficava fixa no horário em que o módulo foi importado
    # (`default=datetime.utcnow()`); agora é o horário de criação de verdade.
    created_on: datetime = field(default_factory=utcnow)
    updated_on: datetime = field(default_factory=utcnow)
