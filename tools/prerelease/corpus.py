# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Build the phrase sets the pre-release tools run through two versions

    python corpus.py OUTDIR

writes four JSON files into OUTDIR:

    phrases.json        the main set: {group: [phrase, ...]}, about 48,000 phrases
    phrases_upper.json  the same phrases upper-cased
    long_texts.json     6,000 seeded texts of 2 to 7 phrases joined together
    locales.json        phrases built from the month, weekday, modifier and unit
                        names of each locale, read from the parsedatetime that
                        runs this script

Everything but locales.json is generated from the lists below, so the same
phrases are used on every run. Use the current tree's interpreter to run it.
"""

import itertools
import json
import random
import sys
from pathlib import Path

EXTRA_FOR_LONG_TEXTS = [
    "May 27: 3pm",
    "25th of last month",
    "an hour and a half",
    "the day after tomorrow",
    "6 p.m.",
    '"noon"',
]
JOINERS = [" ", ", ", " and ", " then - ", ". ", " the team said ", "-", "\n"]

# Locales whose data comes from PyICU when it is installed; without it they
# fall back to en_US, which the report says.
ICU_LOCALES = [
    "de_AT",
    "es_MX",
    "fr_CA",
    "he_IL",
    "it_IT",
    "ja_JP",
    "ko_KR",
    "pl_PL",
    "sv_SE",
    "tr_TR",
    "zh_CN",
]


def phrases():
    """The main phrase set, as {group: [phrase, ...]} without duplicates"""
    G = {}
    nums = ["1", "2", "10", ".5", "1.5", "2.5", "one", "two", "a", "an", "0.5", "-.5"]
    units = [
        "s",
        "sec",
        "secs",
        "second",
        "seconds",
        "m",
        "min",
        "mins",
        "minute",
        "minutes",
        "h",
        "hr",
        "hrs",
        "hour",
        "hours",
        "d",
        "day",
        "days",
        "w",
        "wk",
        "wks",
        "week",
        "weeks",
        "mth",
        "mths",
        "month",
        "months",
        "y",
        "yr",
        "yrs",
        "year",
        "years",
    ]
    suf = ["", " ago", " from now", " later", " before tomorrow", " after friday"]
    pre = ["", "in ", "for ", "about "]
    G["units"] = [
        f"{p}{n} {u}{s}" for p, n, u, s in itertools.product(pre, nums, units, suf)
    ] + [f"{n}{u}" for n, u in itertools.product(nums[:6], units)]
    G["endweek"] = [
        f"{e}{m}{u}{t}"
        for e in ["end of ", "end of the ", "eo", ""]
        for m in ["this ", "next ", "last ", "the ", ""]
        for u in ["week", "month", "year", "day", "weekend", "eow", "eom", "eoy"]
        for t in ["", " at 3pm", " at noon", "  9am"]
    ] + [
        "eow",
        "eom",
        "eoy",
        "end of week",
        "end of next week at 3pm",
        "end of last week",
        "by the end of next week",
        "end of next week friday",
    ]
    mods = [
        "next",
        "last",
        "this",
        "previous",
        "prior",
        "prev",
        "past",
        "end of",
        "beginning of",
        "first day of",
        "last day of",
        "eom",
        "eoy",
        "next 2",
        "last 3",
        "2",
    ]
    G["modmeta"] = [
        f"{m} {u}{t}"
        for m in mods
        for u in [
            "second",
            "minute",
            "hour",
            "day",
            "week",
            "month",
            "year",
            "weekday",
            "monday",
            "friday",
            "night",
            "morning",
            "weekend",
            "quarter",
        ]
        for t in ["", " at 5pm", " 9am"]
    ] + [
        "eom",
        "eoy",
        "end of month",
        "end of year",
        "this month",
        "this year",
        "next year",
        "last year",
    ]
    tm = [
        "6",
        "6:30",
        "10",
        "3",
        "5:15",
        "9:30",
        "12",
        "1",
        "11",
        "5:45",
        "8",
        "2",
        "4",
        "7:15",
        "10:30",
    ]
    rng = []
    for a, b in itertools.product(tm, tm):
        for ma, mb in [
            ("", "am"),
            ("", "pm"),
            ("am", "am"),
            ("pm", "pm"),
            ("", ""),
            ("am", "pm"),
            ("pm", "am"),
        ]:
            for sep in [" - ", "-", " to "]:
                rng.append(f"{a}{ma}{sep}{b}{mb}")
    G["timeranges"] = [
        f"{w}{r}{t}"
        for r in rng
        for w in ["", "meeting "]
        for t in ["", " apples", " people"]
    ] + [f"{w}{r}" for r in rng[:200] for w in ["tomorrow ", "friday ", "dec 5 "]]
    d1 = [
        "jan 5",
        "dec 20",
        "march 1st",
        "nov 5",
        "dec 28",
        "december 31",
        "feb 1",
        "sep 4",
        "aug 21",
        "jan 30",
    ]
    d2 = ["8", "dec 28", "8th", "sep 4", "13", "jan 3", "5", "28", "sept 4"]
    yrs = ["", ", 2027", " 2027", ", 2028", ", 2007", " 2020"]
    dr = (
        [f"{a} - {b}{y}" for a in d1 for b in d2 for y in yrs]
        + [f"{a}-{b}{y}" for a in d1 for b in d2[:4] for y in yrs[:3]]
        + [f"{a} to {b}{y}" for a in d1[:5] for b in d2[:5] for y in yrs[:3]]
        + [f"{a} 2027 - {b}" for a in d1[:4] for b in d2[:3]]
    )
    G["dateranges"] = [
        f"{w}{r}{t}"
        for r in dr
        for w in ["", "meeting ", "from "]
        for t in ["", " at 5pm", " apples"]
    ] + [
        "march 3 - 13 at 5pm",
        "25 - 31 december",
        "25 - 31 december 2027",
        "dec 20 - dec 28",
        "nov 5 - nov 8",
        "10pm - 2am",
        "11pm - 1am",
        "10 - 2pm",
        "22:00 - 02:00",
        "dec 28 - dec 20",
        "today - tomorrow",
        "tomorrow - friday",
        "monday - friday",
        "mon - fri",
        "this week",
        "jan 1 2020 - jan 5 2020",
    ]
    od = [
        "first",
        "second",
        "third",
        "fourth",
        "fifth",
        "sixth",
        "tenth",
        "eleventh",
        "twelfth",
        "twentieth",
        "twenty first",
        "twenty-second",
        "twenty third",
        "thirtieth",
        "thirty first",
        "thirty-first",
        "2nd",
        "21st",
        "3rd",
        "11th",
    ]
    mo = ["november", "nov", "may", "dec", "december", "feb", "february", "xyz"]
    G["ordinals"] = (
        [
            f"{o} of {m}{y}{t}"
            for o in od
            for m in mo
            for y in ["", " 2020", " 2027"]
            for t in ["", " at 5pm", " 9am"]
        ]
        + [f"the {o} of {m}" for o in od[:10] for m in mo[:4]]
        + [
            "the second of three talks",
            "second",
            "a second",
            "in a second",
            "second tuesday",
            "first monday of march",
            "the first",
            "first of the month",
            "second of",
            "first of",
            "second of nov and third of dec",
            "1st of march and second of may",
            "last second",
            "every second day",
            "second half",
            "the second week of may",
            "first thing tomorrow",
            "first of nov",
            "second thursday of november",
            "tomorrow second of nov",
            "second of next month",
            "the first of next month",
        ]
    )
    G["past"] = [
        f"{a}{p} {b}"
        for a in ["", "the ", "in the ", "half ", "quarter ", "20 ", "ten ", "5 "]
        for p in ["past"]
        for b in [
            "5 years",
            "week",
            "3 days",
            "midnight",
            "noon",
            "5",
            "3",
            "tuesday",
            "due",
            "2 weeks",
            "5 minutes",
            "year",
            "month",
            "hour",
            "few days",
            "present",
            "tense",
        ]
    ] + [
        "in the past",
        "past",
        "last 5 years",
        "last year",
        "half past five",
        "quarter past 3",
        "twenty past four",
        "10 past 4",
        "5 past noon",
        "a month past due",
        "days past",
        "past midnight",
        "past 5 years",
        "past 3 months",
        "in the past 5 years",
        "the past year",
        "over the past 3 days",
    ]
    G["dots"] = (
        [
            "1.5 hours",
            "v1.5",
            "v.5",
            "3.5.2020",
            "12.05.2020",
            "10.30",
            "at 10.30",
            "4.15pm",
            ".5",
            "version .5 released tomorrow",
            "x.5 days ago",
            "0.5 hours",
            "-.5 hours",
            ".5h",
            "2 .5 hours",
            ".5 days",
            ".25 weeks",
            "1 .5",
            "at .5",
            "3 .5",
            "tomorrow .5 hours",
            "in .5 hours",
            ".5 hours ago",
            ".5 hrs",
            "5.5.5",
            "1.2.3",
            "10.5.2020 at 3pm",
            "jan .5",
            "dec 5.5",
            "2.5h",
            "1.5d",
            ".5m",
            ".5 min",
            "0.5.2020",
            "page .5 tomorrow",
            "$.5 tomorrow",
            ".5",
            "..5 hours",
            "5..5 hours",
            "5. 5 hours",
            "a .5",
            "tuesday .5 days",
        ]
        + [
            f"{a}.{b}.{c}"
            for a in ["1", "5", "12", "25"]
            for b in ["1", "5", "12"]
            for c in ["2020", "20"]
        ]
        + [
            f"{a}.{b}"
            for a in ["1", "5", "10", "12", "23"]
            for b in ["5", "30", "15", "00", "59"]
        ]
    )
    G["nlp"] = [
        "remind me today tomorrow",
        "today tomorrow",
        "tomorrow today",
        "10/11/12 11/12/13 12/13/14",
        "Monday August 5th at 9PM",
        "Monday August 5th",
        "monday 5 august",
        "5th august 2020 at 9pm",
        "august 5th 9pm",
        "the 5th of august",
        "jan 1 jan 2",
        "1/2/2020 3/4/2020",
        "tomorrow at 5pm today at 3pm",
        "monday tuesday",
        "lunch tomorrow dinner friday",
        "meet me tomorrow and then on friday and again next monday",
        "next friday at noon and tomorrow",
        "from monday to friday",
        "tomorrow morning",
        "tonight",
        "in 5 minutes and in 2 hours",
        "today at 3pm tomorrow at 5pm",
        "friday saturday sunday",
        "dec 5 dec 6 dec 7",
        "tomorrow 5pm",
        "5pm tomorrow",
        "tomorrow tomorrow",
        "yesterday today tomorrow",
        "monday at 5pm",
        "friday march 5th 2027",
        "next week monday",
        "monday next week",
        "5pm 6pm",
        "5pm tomorrow 6pm",
        "2020-12-13 2020-12-14",
        "december 13 december 14 2020",
        "the day after tomorrow",
        "last night at the concert",
        "in 2 days 3 days ago",
        "noon midnight",
        "today tonight",
        "this friday next friday",
        "lunch at noon tomorrow",
        "call on monday at 9am or tuesday at 10am",
        "wed thu fri",
        "tomorrow, friday",
        "tomorrow and friday",
        "between 5pm and 6pm tomorrow",
        "2 weeks ago today",
        "sat sun",
        "mon 5th",
        "tuesday the 6th",
        "mar 5 mar 6 2021",
        "today at 5 tomorrow at 6",
        "Aug 5, 2020 Aug 6, 2020",
        "5 Aug 6 Aug",
        "tomorrow 9am 10am",
        "9am 10am tomorrow",
        "İstanbul tomorrow",
        "ÇİĞ tomorrow at 5pm",
        "ıstanbul tomorrow",
        "İİ tomorrow İİİ friday",
        "Kadıköy İstanbul next friday",
        "İ",
        "İstanbul İzmir tomorrow",
    ]
    G["nlp"] += [
        f"{a} {b}"
        for a in [
            "today",
            "tomorrow",
            "yesterday",
            "monday",
            "5pm",
            "dec 5",
            "next week",
            "noon",
            "tonight",
            "1/2/2020",
            "2020-12-13",
        ]
        for b in [
            "today",
            "tomorrow",
            "yesterday",
            "friday",
            "6pm",
            "dec 6",
            "next month",
            "midnight",
            "3/4/2020",
            "2020-12-14",
        ]
    ]
    G["nlp"] += [
        f"call me {a} then {b} please"
        for a in ["today", "tomorrow at 5pm", "on monday", "dec 5", "in 2 hours"]
        for b in ["today", "tomorrow", "on friday", "at 6pm", "dec 6", "in 3 days"]
    ]
    G["nlp"] += [
        f"İstanbul {x}" for x in ["tomorrow", "friday at 5pm", "dec 5", "in 2 hours"]
    ] + [f"{x} İstanbul" for x in ["tomorrow", "friday", "in 2 hours"]]
    for k in G:
        G[k] = list(dict.fromkeys(G[k]))
    return G


def long_texts(groups, count=6000, seed=7):
    """Texts of 2 to 7 phrases joined by punctuation, a third of them title-cased"""
    pool = [p for group in groups.values() for p in group] + EXTRA_FOR_LONG_TEXTS
    rng = random.Random(seed)
    texts = []
    for i in range(count):
        text = "".join(
            rng.choice(pool) + rng.choice(JOINERS) for _ in range(rng.randint(2, 7))
        )
        texts.append(text.title() if i % 3 == 0 else text)
    return {"long": texts}


def locale_phrases():
    """
    {"en_US": {"icu": False, "phrases": [...]}, ...}: phrases built from the
    names in each locale of the parsedatetime that runs this
    """
    import parsedatetime as pdt

    # the module name parsedatetime itself uses (PyICU installs it as "icu")
    from parsedatetime.pdt_locales.icu import pyicu

    have_icu = pyicu is not None
    names = ["en_US", "en_AU", "en_GB", "de_DE", "es", "fr_FR"]
    names += ["nl_NL", "pt_BR", "ru_RU"]
    entries = [(name, False) for name in names]
    if have_icu:
        entries += [(name, True) for name in names + ICU_LOCALES]
    result = {}
    for name, icu in entries:
        key = "%s%s" % (name, "+icu" if icu else "")
        try:
            loc = pdt.Constants(name, usePyICU=icu).locale
        except Exception as err:
            result[key] = {"icu": icu, "error": type(err).__name__, "phrases": []}
            continue
        result[key] = {"icu": icu, "phrases": _phrases_for(loc)}
    return result


def _phrases_for(loc):
    months = [m[0] if isinstance(m, (list, tuple)) else m for m in loc.Months][:12]
    weekdays = list(loc.Weekdays)[:7]
    modifiers = list(loc.Modifiers.keys())[:12]
    units = []
    if isinstance(loc.units, dict):
        units = [u for v in loc.units.values() for u in v[:2]][:14]
    numbers = list(getattr(loc, "numbers", {}).keys())[:10]
    out = set()
    for m in months:
        out.add(m)
        for d in ("1", "5", "23"):
            out.update((f"{d} {m}", f"{m} {d}", f"{d} {m} 2027", f"{m} {d} 5pm"))
    for w in weekdays:
        out.add(w)
        out.update(f"{mod} {w}" for mod in modifiers)
    for mod in modifiers:
        for u in units:
            out.update((f"{mod} {u}", f"3 {u} {mod}", f"{u} {mod}"))
    for n in numbers:
        out.update(f"{n} {u}" for u in units[:6])
    for t in ("5pm", "17:30", "5:30 pm", "12:00", "noon", "midnight"):
        out.add(t)
        for w in weekdays[:3]:
            out.update((f"{w} {t}", f"{t} {w}"))
    for u in units[:8]:
        for k in ("1", "2", "10"):
            out.update((f"{k} {u}", f"in {k} {u}"))
    return sorted(out)


def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    out = Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    groups = phrases()
    files = {
        "phrases.json": groups,
        "phrases_upper.json": {k: [p.upper() for p in v] for k, v in groups.items()},
        "long_texts.json": long_texts(groups),
        "locales.json": locale_phrases(),
    }
    for name, data in files.items():
        (out / name).write_text(json.dumps(data), encoding="utf-8")
    print(
        "phrases %d, long texts %d, locales %d"
        % (
            sum(len(v) for v in groups.values()),
            len(files["long_texts.json"]["long"]),
            len(files["locales.json"]),
        )
    )


if __name__ == "__main__":
    main(sys.argv)
