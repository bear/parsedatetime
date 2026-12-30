# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from .base import *  # noqa

# don't use an unicode string
localeID = "de_DE"
dateSep = ["."]
timeSep = [":"]
meridian = []
usesMeridian = False
uses24 = True
decimal_mark = ","

# "um 5 Uhr", "um fünf Uhr" or "um 5h" means 05:00 anywhere in the text (unless
# followed by a smaller duration unit such as "30min"). Bare "um 5" only matches
# at the end so phrases like "um 5 Stunden" or "um 5 Prozent" stay untouched.
# "um ein Uhr" is a time, but "um ein", "um eine" and "um einen" are not.
clockHour = (
    r"\bum\s+(?!eine?[mnr]?\b(?!\s+uhr\b))(?P<hour>[01]?\d|2[0-3]|[^\W\d_]+)"
    r"(?:\s+uhr\b|\s*h\b|(?=[.!?]?$))"
)
clockHourFormat = "%s:00"
hourDurationAfter = r"\s*(?:stunden?\b|\d+\s*(?:min(?:uten?)?|sek(?:unden?)?|m|s)\b)"

Weekdays = [
    "montag",
    "dienstag",
    "mittwoch",
    "donnerstag",
    "freitag",
    "samstag",
    "sonntag",
]
shortWeekdays = ["mo", "di", "mi", "do", "fr", "sa", "so"]
Months = [
    "januar",
    "februar",
    "märz|maerz",
    "april",
    "mai",
    "juni",
    "juli",
    "august",
    "september",
    "oktober",
    "november",
    "dezember",
]
shortMonths = [
    "jan",
    "feb",
    "mrz|mär",
    "apr",
    "mai",
    "jun",
    "jul",
    "aug",
    "sep|sept",
    "okt",
    "nov",
    "dez",
]

dateFormats = {
    "full": "EEEE, d. MMMM yyyy",
    "long": "d. MMMM yyyy",
    "medium": "dd.MM.yyyy",
    "short": "dd.MM.yy",
}

timeFormats = {
    "full": "HH:mm:ss v",
    "long": "HH:mm:ss z",
    "medium": "HH:mm:ss",
    "short": "HH:mm",
}

dp_order = ["d", "m", "y"]

# The compounds ("einundzwanzig") are not listed: they need a rule, see
# notes/number-words-by-rule.md.
numbers = {
    **numbers,
    "null": 0,
    "ein": 1,
    "eine": 1,
    "einen": 1,
    "einem": 1,
    "einer": 1,
    "eins": 1,
    "zwei": 2,
    "drei": 3,
    "vier": 4,
    "fünf": 5,
    "sechs": 6,
    "sieben": 7,
    "acht": 8,
    "neun": 9,
    "zehn": 10,
    "elf": 11,
    "zwölf": 12,
    "dreizehn": 13,
    "vierzehn": 14,
    "fünfzehn": 15,
    "sechzehn": 16,
    "siebzehn": 17,
    "achtzehn": 18,
    "neunzehn": 19,
    "zwanzig": 20,
    "dreißig": 30,
    "dreissig": 30,
    "vierzig": 40,
    "fünfzig": 50,
    "sechzig": 60,
    "siebzig": 70,
    "achtzig": 80,
    "neunzig": 90,
}

# the short version would be a capital M,
# as I understand it we can't distinguish
# between m for minutes and M for months.
units = {
    "seconds": ["sekunde", "sekunden", "sek", "s"],
    "minutes": ["minute", "minuten", "min", "m"],
    "hours": ["stunde", "stunden", "std", "h"],
    "days": ["tag", "tage", "tagen", "t"],
    "weeks": ["woche", "wochen", "w"],
    "months": ["monat", "monate", "monaten"],
    "years": ["jahr", "jahre", "jahren", "j"],
}

re_values = re_values.copy()
re_values.update(
    {
        "specials": "am|dem|der|im|in|den|zum",
        "timeseparator": ":",
        "rangeseparator": "-",
        "daysuffix": "",
        "qunits": "h|m|s|t|w|m|j",
        "now": ["jetzt"],
    }
)

# Used to adjust the returned date before/after the source
# still looking for insight on how to translate all of them to german.
Modifiers = {
    "from": 1,
    "before": -1,
    "after": 1,
    "vergangener": -1,
    "vergangene": -1,
    "vergangenen": -1,
    "vergangenes": -1,
    "vorheriger": -1,
    "vorherige": -1,
    "vorherigen": -1,
    "vorheriges": -1,
    "vor": -1,
    "prev": -1,
    "letzter": -1,
    "letzte": -1,
    "letzten": -1,
    "letztes": -1,
    "nächster": 1,
    "nächste": 1,
    "nächsten": 1,
    "nächstes": 1,
    "dieser": 0,
    "diese": 0,
    "diesen": 0,
    "dieses": 0,
    "previous": -1,
    "in a": 2,
    "end of": 0,
    "eod": 0,
    "eo": 0,
}

# morgen/abermorgen does not work, see
# http://code.google.com/p/parsedatetime/issues/detail?id=19
dayOffsets = {
    "morgen": 1,
    "heute": 0,
    "gestern": -1,
    "vorgestern": -2,
    "übermorgen": 2,
}

# special day and/or times, i.e. lunch, noon, evening
# each element in the dictionary is a dictionary that is used
# to fill in any value to be replace - the current date/time will
# already have been populated by the method buildSources
re_sources = {
    "mittag": {"hr": 12, "mn": 0, "sec": 0},
    "mittags": {"hr": 12, "mn": 0, "sec": 0},
    "mittagessen": {"hr": 12, "mn": 0, "sec": 0},
    "morgen": {"hr": 6, "mn": 0, "sec": 0},
    "morgens": {"hr": 6, "mn": 0, "sec": 0},
    "frühstück": {"hr": 8, "mn": 0, "sec": 0},
    "abendessen": {"hr": 19, "mn": 0, "sec": 0},
    "abend": {"hr": 18, "mn": 0, "sec": 0},
    "abends": {"hr": 18, "mn": 0, "sec": 0},
    "mitternacht": {"hr": 0, "mn": 0, "sec": 0},
    "nacht": {"hr": 21, "mn": 0, "sec": 0},
    "nachts": {"hr": 21, "mn": 0, "sec": 0},
    "heute abend": {"hr": 21, "mn": 0, "sec": 0},
    "heute nacht": {"hr": 21, "mn": 0, "sec": 0},
    "feierabend": {"hr": 17, "mn": 0, "sec": 0},
}
