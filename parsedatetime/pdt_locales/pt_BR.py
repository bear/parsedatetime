# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from .base import *  # noqa

# don't use an unicode string
localeID = "pt_BR"
dateSep = ["/"]
usesMeridian = False
uses24 = True
decimal_mark = ","

Weekdays = [
    "segunda-feira",
    "terça-feira",
    "quarta-feira",
    "quinta-feira",
    "sexta-feira",
    "sábado",
    "domingo",
]
shortWeekdays = [
    "seg",
    "ter",
    "qua",
    "qui",
    "sex",
    "sáb",
    "dom",
]
Months = [
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
]
shortMonths = [
    "jan",
    "fev",
    "mar",
    "abr",
    "mai",
    "jun",
    "jul",
    "ago",
    "set",
    "out",
    "nov",
    "dez",
]
dateFormats = {
    "full": "EEEE, d' de 'MMMM' de 'yyyy",
    "long": "d' de 'MMMM' de 'yyyy",
    "medium": "dd-MM-yy",
    "short": "dd/MM/yyyy",
}

timeFormats = {
    "full": "HH'H'mm' 'ss z",
    "long": "HH:mm:ss z",
    "medium": "HH:mm:ss",
    "short": "HH:mm",
}

dp_order = ["d", "m", "y"]

# "5 de março de 2027"
re_values = re_values.copy()
re_values.update(
    {
        "dayofmonth": "of|de",
        "qunits": "h|m|s|d",
        "yearprefix": r"(?(mthname)(?:de\s+(?=\d{4}\b))?)",
    }
)

# "ago" is short for "agosto" here, not the English modifier
Modifiers = {k: v for k, v in Modifiers.items() if k != "ago"}
# "3 dias atrás" and "há 3 dias" both mean three days ago
Modifiers.update({"atrás": -1, "há": -1})

units = {
    "seconds": ["segundo", "segundos", "seg", "s"],
    "minutes": ["minuto", "minutos", "min", "m"],
    "hours": ["hora", "horas", "h"],
    "days": ["dia", "dias", "d"],
    "weeks": ["semana", "semanas"],
    "months": ["mês", "meses"],
    "years": ["ano", "anos"],
}
