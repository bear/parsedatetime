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
        "now": [*re_values["now"], "agora", "agora mesmo"],
        "yearprefix": r"(?(mthname)(?:de\s+(?=\d{4}\b))?)",
    }
)

# "ago" is short for "agosto" here, not the English modifier
Modifiers = {k: v for k, v in Modifiers.items() if k != "ago"}
# "3 dias atrás" and "há 3 dias" both mean three days ago
Modifiers.update({"atrás": -1, "há": -1})

dayOffsets = {
    **dayOffsets,
    "depois de amanhã": 2,
    "depois de amanha": 2,
    "amanhã": 1,
    "amanha": 1,
    "hoje": 0,
    "ontem": -1,
    "anteontem": -2,
    "antes de ontem": -2,
}

# Only phrases that name a time of day are listed: "tarde" on its own is also
# "late", "meio dia" is also "half a day", and in "3 horas da tarde" the word
# belongs to the hour
re_sources = {
    **re_sources,
    "meio-dia": {"hr": 12, "mn": 0, "sec": 0},
    "ao meio dia": {"hr": 12, "mn": 0, "sec": 0},
    "meia-noite": {"hr": 0, "mn": 0, "sec": 0},
    "meia noite": {"hr": 0, "mn": 0, "sec": 0},
    "de manhã": {"hr": 6, "mn": 0, "sec": 0},
    "pela manhã": {"hr": 6, "mn": 0, "sec": 0},
    "esta manhã": {"hr": 6, "mn": 0, "sec": 0},
    "à tarde": {"hr": 13, "mn": 0, "sec": 0},
    "de tarde": {"hr": 13, "mn": 0, "sec": 0},
    "esta tarde": {"hr": 13, "mn": 0, "sec": 0},
    "à noite": {"hr": 21, "mn": 0, "sec": 0},
    "de noite": {"hr": 21, "mn": 0, "sec": 0},
    "esta noite": {"hr": 21, "mn": 0, "sec": 0},
}

units = {
    "seconds": ["segundo", "segundos", "seg", "s"],
    "minutes": ["minuto", "minutos", "min", "m"],
    "hours": ["hora", "horas", "h"],
    "days": ["dia", "dias", "d"],
    "weeks": ["semana", "semanas"],
    "months": ["mês", "meses"],
    "years": ["ano", "anos"],
}
