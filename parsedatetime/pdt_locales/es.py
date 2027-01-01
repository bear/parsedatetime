# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from .base import *  # noqa

# don't use an unicode string
localeID = "es"
dateSep = ["/"]
usesMeridian = True
uses24 = True
decimal_mark = ","

Weekdays = [
    "lunes",
    "martes",
    "miércoles|miercoles",
    "jueves",
    "viernes",
    "sábado|sabado",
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
    "sep|sept",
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

# Only unqualified "mañana" is tomorrow.
morning = r"\b(?:(?:(?:por|de)\s+)?la|esta|por|de)\s+mañana\b"
clockHour = r"\ba\s+las\s+(?P<hour>[01]?\d|2[0-3])\b(?!:\d|\s*[ap]\.?m\b)"
clockHourFormat = "%s:00"

dayOffsets = {
    **dayOffsets,
    "anteayer": -2,
    "antes de ayer": -2,
    "antier": -2,
    "ayer": -1,
    "hoy": 0,
    "mañana": 1,
    "pasado mañana": 2,
}

# "ago" is short for "agosto" here, not the English modifier
Modifiers = {k: v for k, v in Modifiers.items() if k != "ago"}

# "5 de enero de 2027"
re_values = re_values.copy()
re_values.update(
    {
        "morning": morning,
        "nlptime": f"{morning}|{clockHour}",
        "timeconnector": ["a", "las"],
        "meridian": r"am|pm|a\.m\.|p\.m\.",
        # "1º de enero", "1.º de enero" and "1ro de enero"
        "daysuffix": r"rd|st|nd|th|\.?º|ro",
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
