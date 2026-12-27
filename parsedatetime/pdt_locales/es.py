# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from .base import *  # noqa

# don't use an unicode string
localeID = "es"
dateSep = ["/"]
usesMeridian = False
uses24 = True
decimal_mark = ","

Weekdays = [
    "lunes",
    "martes",
    "miércoles",
    "jueves",
    "viernes",
    "sábado",
    "domingo",
]
shortWeekdays = [
    "lun",
    "mar",
    "mié",
    "jue",
    "vie",
    "sáb",
    "dom",
]
Months = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]
shortMonths = [
    "ene",
    "feb",
    "mar",
    "abr",
    "may",
    "jun",
    "jul",
    "ago",
    "sep",
    "oct",
    "nov",
    "dic",
]
dateFormats = {
    "full": "EEEE d' de 'MMMM' de 'yyyy",
    "long": "d' de 'MMMM' de 'yyyy",
    "medium": "dd-MMM-yy",
    "short": "d/MM/yy",
}

timeFormats = {
    "full": "HH'H'mm' 'ss z",
    "long": "HH:mm:ss z",
    "medium": "HH:mm:ss",
    "short": "HH:mm",
}

dp_order = ["d", "m", "y"]

# "ago" is short for "agosto" here, not the English modifier
Modifiers = {k: v for k, v in Modifiers.items() if k != "ago"}

# "5 de enero de 2027"
re_values = re_values.copy()
re_values.update(
    {
        "dayofmonth": "of|de",
        "qunits": "h|m|s|d",
        "yearprefix": r"(?(mthname)(?:(?:de|del)\s+(?=\d{4}\b))?)",
    }
)

units = {
    "seconds": ["segundo", "segundos", "seg", "s"],
    "minutes": ["minuto", "minutos", "min", "m"],
    "hours": ["hora", "horas", "h"],
    "days": ["día", "días", "dia", "dias", "d"],
    "weeks": ["semana", "semanas"],
    "months": ["mes", "meses"],
    "years": ["año", "años", "ano", "anos"],
}
