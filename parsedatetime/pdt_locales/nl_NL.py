# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from .base import *  # noqa

# don't use an unicode string
localeID = "nl_NL"
dateSep = ["-", "/"]
timeSep = [":"]
meridian = []
usesMeridian = False
uses24 = True
decimal_mark = ","

# "om 5u", "om 5 uur" or "om vijf uur" means 05:00 anywhere in the text (unless
# followed by a smaller duration unit such as "30min").
clockHour = r"\bom\s+(?P<hour>[01]?\d|2[0-3]|[^\W\d_]+)\s*(?:uur|[uh])\b"
clockHourFormat = "%s:00"
hourDurationAfter = r"\s*\d+\s*(?:min(?:uten?)?|sec(?:onden?)?|m|s)\b"

Weekdays = [
    "maandag",
    "dinsdag",
    "woensdag",
    "donderdag",
    "vrijdag",
    "zaterdag",
    "zondag",
]
shortWeekdays = [
    "ma",
    "di",
    "wo",
    "do",
    "vr",
    "za",
    "zo",
]
Months = [
    "januari",
    "februari",
    "maart",
    "april",
    "mei",
    "juni",
    "juli",
    "augustus",
    "september",
    "oktober",
    "november",
    "december",
]
shortMonths = [
    "jan",
    "feb",
    "mrt|mar",
    "apr",
    "mei",
    "jun",
    "jul",
    "aug",
    "sep",
    "okt",
    "nov",
    "dec",
]
dateFormats = {
    "full": "EEEE, dd MMMM yyyy",
    "long": "dd MMMM yyyy",
    "medium": "dd-MM-yyyy",
    "short": "dd-MM-yy",
}

timeFormats = {
    "full": "HH:mm:ss v",
    "long": "HH:mm:ss z",
    "medium": "HH:mm:ss",
    "short": "HH:mm",
}

dp_order = ["d", "m", "y"]

# "één" is "een" written so that it is not taken for the article. The compounds
# ("eenentwintig") are not listed: they need a rule, see
# notes/number-words-by-rule.md.
numbers = {
    **numbers,
    "nul": 0,
    "een": 1,
    "één": 1,
    "twee": 2,
    "drie": 3,
    "vier": 4,
    "vijf": 5,
    "zes": 6,
    "zeven": 7,
    "acht": 8,
    "negen": 9,
    "tien": 10,
    "elf": 11,
    "twaalf": 12,
    "dertien": 13,
    "veertien": 14,
    "vijftien": 15,
    "zestien": 16,
    "zeventien": 17,
    "achttien": 18,
    "negentien": 19,
    "twintig": 20,
    "dertig": 30,
    "veertig": 40,
    "vijftig": 50,
    "zestig": 60,
    "zeventig": 70,
    "tachtig": 80,
    "negentig": 90,
}

# the short version would be a capital M,
# as I understand it we can't distinguish
# between m for minutes and M for months.
units = {
    "seconds": ["seconde", "seconden", "sec", "s"],
    "minutes": ["minuut", "minuten", "min", "m"],
    "hours": ["uren", "uur", "h", "u"],
    "days": ["dagen", "dag", "d"],
    "weeks": ["week", "weken", "w"],
    "months": ["maanden", "maand"],
    "years": ["jaar", "jaren", "j"],
}

re_values = re_values.copy()
re_values.update(
    {
        "specials": "om",
        "timeseparator": ":",
        "rangeseparator": "-",
        "daysuffix": " |de|ste|e",
        "qunits": "h|m|s|d|w|m|j",
        "now": ["nu"],
    }
)

# Used to adjust the returned date before/after the source
# still looking for insight on how to translate all of them to dutch.
Modifiers = {
    "vanaf": 1,
    "voor": -1,
    "geleden": -1,
    "na": 1,
    "eergisteren": -1,
    "prev": -1,
    "laatste": -1,
    "volgende": 1,
    "volgend": 1,
    "deze": 0,
    "heden": 0,
    "vorige": -1,
    "vorig": -1,
    "over": 2,
    "eind van": 0,
    "einde van": 0,
}

# morgen/overmorgen does not work, see
# http://code.google.com/p/parsedatetime/issues/detail?id=19
dayOffsets = {
    "morgen": 1,
    "vandaag": 0,
    "gisteren": -1,
    "eergisteren": -2,
    "overmorgen": 2,
}

# special day and/or times, i.e. lunch, noon, evening
# each element in the dictionary is a dictionary that is used
# to fill in any value to be replace - the current date/time will
# already have been populated by the method buildSources
re_sources = {
    "middag": {"hr": 12, "mn": 0, "sec": 0},
    "middags": {"hr": 12, "mn": 0, "sec": 0},
    "vanmiddag": {"hr": 12, "mn": 0, "sec": 0},
    "lunch": {"hr": 12, "mn": 0, "sec": 0},
    "morgen": {"hr": 6, "mn": 0, "sec": 0},
    "morgens": {"hr": 6, "mn": 0, "sec": 0},
    "vanmorgen": {"hr": 6, "mn": 0, "sec": 0},
    "ontbijt": {"hr": 8, "mn": 0, "sec": 0},
    "avondeten": {"hr": 19, "mn": 0, "sec": 0},
    "avond": {"hr": 18, "mn": 0, "sec": 0},
    "avonds": {"hr": 18, "mn": 0, "sec": 0},
    "middernacht": {"hr": 0, "mn": 0, "sec": 0},
    "nacht": {"hr": 21, "mn": 0, "sec": 0},
    "nachts": {"hr": 21, "mn": 0, "sec": 0},
    "vanavond": {"hr": 21, "mn": 0, "sec": 0},
    "vannacht": {"hr": 21, "mn": 0, "sec": 0},
}
