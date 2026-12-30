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
    "terça-feira|terca-feira",
    "quarta-feira",
    "quinta-feira",
    "sexta-feira",
    "sábado|sabado",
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

# Used to parse expressions like "em cinco dias"
numbers = {
    "zero": 0,
    "um": 1,
    "uma": 1,
    "dois": 2,
    "duas": 2,
    "três": 3,
    "tres": 3,
    "quatro": 4,
    "cinco": 5,
    "seis": 6,
    "sete": 7,
    "oito": 8,
    "nove": 9,
    "dez": 10,
    "onze": 11,
    "doze": 12,
    "treze": 13,
    "catorze": 14,
    "quatorze": 14,
    "quinze": 15,
    "dezesseis": 16,
    "dezessete": 17,
    "dezoito": 18,
    "dezenove": 19,
    "vinte": 20,
    "trinta": 30,
    "quarenta": 40,
    "cinquenta": 50,
    "sessenta": 60,
    "setenta": 70,
    "oitenta": 80,
    "noventa": 90,
    "cem": 100,
    "cento": 100,
    "duzentos": 200,
    "duzentas": 200,
    "trezentos": 300,
    "trezentas": 300,
    "quatrocentos": 400,
    "quatrocentas": 400,
    "quinhentos": 500,
    "quinhentas": 500,
    "seiscentos": 600,
    "seiscentas": 600,
    "setecentos": 700,
    "setecentas": 700,
    "oitocentos": 800,
    "oitocentas": 800,
    "novecentos": 900,
    "novecentas": 900,
}

# "vinte e um", also written without the "e": the part before the last word, or
# the tens alone, as in fr_FR. In "10 dez" and "5 de dez" it is the month, also
# before "seg", which is both a weekday and a unit.
number_compounds = (
    r"(?!(?:(?<=\d[\s-])|(?<=\d\sde\s))dez\b)"
    r"(?:(?:vinte|trinta|quarenta|cinquenta|sessenta|setenta|oitenta|noventa)"
    r"(?:\s(?:e\s)?"
    r"(?=(?:uma?|dois|duas|tr[êe]s|quatro|cinco|seis|sete|oito|nove)\b)|\b))?"
)
# "cem", "duzentos", and "cento e" in "cento e trinta"
number_hundreds = (
    r"(?:cem|(?:cento|(?:duz|trez|quatroc|quinh|seisc|setec|oitoc|novec)ent[oa]s)"
    r"(?:\se(?=\s))?)"
)

# "5 de março de 2027"
re_values = re_values.copy()
re_values.update(
    {
        # "1º de janeiro", also typed as "1o de janeiro"
        "daysuffix": r"rd|st|nd|th|\.?º|o",
        "dayofmonth": "of|de",
        "qunits": "h|m|s|d",
        # "duas horas e meia", "um dia e meio"
        "andahalf": r"e\s+mei[ao]",
        "now": [*re_values["now"], "agora", "agora mesmo"],
        "yearprefix": r"(?(mthname)(?:de\s+(?=\d{4}\b))?)",
    }
)

# "ago" is short for "agosto" here, not the English modifier
Modifiers = {k: v for k, v in Modifiers.items() if k != "ago"}
# "3 dias atrás" and "há 3 dias" both mean three days ago, also typed without
# the accents
Modifiers.update({"atrás": -1, "atras": -1, "há": -1, "ha": -1})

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
    "months": ["mês", "mes", "meses"],
    "years": ["ano", "anos"],
}
