# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

locale_keys = set(
    [
        "MonthOffsets",
        "Months",
        "WeekdayOffsets",
        "Weekdays",
        "dateFormats",
        "dateSep",
        "dayOffsets",
        "dp_order",
        "localeID",
        "meridian",
        "Modifiers",
        "re_sources",
        "re_values",
        "shortMonths",
        "shortWeekdays",
        "timeFormats",
        "timeSep",
        "units",
        "uses24",
        "usesMeridian",
        "numbers",
        "number_compounds",
        "number_hundreds",
        "decimal_mark",
        "small",
        "magnitude",
        "ignore",
        "ordinals",
    ]
)

localeID = "en_US"

dateSep = ["/", "."]
timeSep = [":"]
meridian = ["AM", "PM"]
usesMeridian = True
uses24 = True
WeekdayOffsets: dict = {}
MonthOffsets: dict = {}

# always lowercase any lookup values - helper code expects that
Weekdays = [
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]

shortWeekdays = [
    "mon",
    "tues|tue",
    "weds|wed",
    "thurs|thur|thu",
    "fri",
    "sat",
    "sun",
]

Months = [
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
]

shortMonths = [
    "jan",
    "feb",
    "mar",
    "apr",
    "may",
    "jun",
    "jul",
    "aug",
    "sep|sept",
    "oct",
    "nov",
    "dec",
]

# use the same formats as ICU by default
dateFormats = {
    "full": "EEEE, MMMM d, yyyy",
    "long": "MMMM d, yyyy",
    "medium": "MMM d, yyyy",
    "short": "M/d/yy",
}

timeFormats = {
    "full": "h:mm:ss a z",
    "long": "h:mm:ss a z",
    "medium": "h:mm:ss a",
    "short": "h:mm a",
}

dp_order = ["m", "d", "y"]

# Used to parse expressions like "in 5 hours"
numbers = {
    "zero": 0,
    "one": 1,
    "a": 1,
    "an": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "half a": 0.5,
    "half an": 0.5,
}
for _tens, _word in enumerate(
    ("twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"),
    start=2,
):
    numbers[_word] = _tens * 10
    for _digit, _unit in enumerate(
        ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine"),
        start=1,
    ):
        numbers[f"{_word} {_unit}"] = numbers[f"{_word}-{_unit}"] = _tens * 10 + _digit

# days of the month, as in "second of november"
ordinals = {
    "first": 1,
    "second": 2,
    "third": 3,
    "fourth": 4,
    "fifth": 5,
    "sixth": 6,
    "seventh": 7,
    "eighth": 8,
    "ninth": 9,
    "tenth": 10,
    "eleventh": 11,
    "twelfth": 12,
    "thirteenth": 13,
    "fourteenth": 14,
    "fifteenth": 15,
    "sixteenth": 16,
    "seventeenth": 17,
    "eighteenth": 18,
    "nineteenth": 19,
    "twentieth": 20,
    "thirtieth": 30,
}
for _word, _day in list(ordinals.items())[:9]:
    ordinals[f"twenty {_word}"] = ordinals[f"twenty-{_word}"] = 20 + _day
ordinals["thirty first"] = ordinals["thirty-first"] = 31

# A pattern for what may stand before a number word below 20, for the compounds
# that are read by rule instead of being listed in numbers. The value of a
# compound is the sum of the words it is made of, which must all be in numbers.
# The pattern must also match the tens alone, and nothing at all. See fr_FR for
# an example.
number_compounds = ""

# A pattern for the hundreds, which may stand before any number below 100. A
# locale that has number_compounds needs it too.
number_hundreds = ""

decimal_mark = "."


# this will be added to re_values later
units = {
    "seconds": ["second", "seconds", "sec", "secs", "s"],
    "minutes": ["minute", "minutes", "min", "mins", "m"],
    "hours": ["hour", "hours", "hr", "hrs", "h"],
    "days": ["day", "days", "dy", "d"],
    "weeks": ["week", "weeks", "wk", "wks", "w"],
    "months": ["month", "months", "mth", "mths"],
    "years": ["year", "years", "yr", "yrs", "y"],
}


# text constants to be used by later regular expressions
re_values = {
    "specials": "in|on|of|at",
    "timeseparator": ":",
    "rangeseparator": "-",
    "daysuffix": "rd|st|nd|th",
    "meridian": r"am|pm|a\.m\.|p\.m\.|a|p",
    "qunits": "h|m|s|d|w|y",
    "now": ["now", "right now"],
    # "an hour and a half"
    "andahalf": r"and\s+a\s+half",
}

# Used to adjust the returned date before/after the source
Modifiers = {
    "from": 1,
    "before": -1,
    "after": 1,
    "ago": -1,
    "prior": -1,
    "prev": -1,
    "last": -1,
    "next": 1,
    "previous": -1,
    "end of": 0,
    "this": 0,
    "eod": 1,
    "eom": 1,
    "eoy": 1,
}

dayOffsets = {
    "tomorrow": 1,
    "today": 0,
    "yesterday": -1,
}

# special day and/or times, i.e. lunch, noon, evening
# each element in the dictionary is a dictionary that is used
# to fill in any value to be replace - the current date/time will
# already have been populated by the method buildSources
re_sources = {
    "noon": {"hr": 12, "mn": 0, "sec": 0},
    "afternoon": {"hr": 13, "mn": 0, "sec": 0},
    "lunch": {"hr": 12, "mn": 0, "sec": 0},
    "morning": {"hr": 6, "mn": 0, "sec": 0},
    "breakfast": {"hr": 8, "mn": 0, "sec": 0},
    "dinner": {"hr": 19, "mn": 0, "sec": 0},
    "evening": {"hr": 18, "mn": 0, "sec": 0},
    "midnight": {"hr": 0, "mn": 0, "sec": 0},
    "night": {"hr": 21, "mn": 0, "sec": 0},
    "tonight": {"hr": 21, "mn": 0, "sec": 0},
    "eod": {"hr": 17, "mn": 0, "sec": 0},
}

small = {
    "zero": 0,
    "one": 1,
    "a": 1,
    "an": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}

magnitude = {
    "thousand": 1000,
    "million": 1000000,
    "billion": 1000000000,
    "trillion": 1000000000000,
    "quadrillion": 1000000000000000,
    "quintillion": 1000000000000000000,
    "sextillion": 1000000000000000000000,
    "septillion": 1000000000000000000000000,
    "octillion": 1000000000000000000000000000,
    "nonillion": 1000000000000000000000000000000,
    "decillion": 1000000000000000000000000000000000,
}

ignore = ("and", ",")

# A bare hour after "at" must end the phrase, so "at 5 hours" stays a
# duration. Without "at", require a 12-hour time followed by "o'clock".
_hour12 = (
    r"(?:0?[1-9]|1[0-2]|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
)
_hour24 = r"(?:[01]?\d|2[0-3])"
englishClockHour = (
    r"\b(?P<at>at\s+)?"
    rf"(?P<hour>(?(at){_hour24}|{_hour12}))"
    r"(?(at)(?=[.!?]?\s*$)|\s+o['\u2019]?\s?clock\b)"
)
