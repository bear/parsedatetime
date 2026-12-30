# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Compare the bundled locales with what ICU says about the same locale

    python icu_drift.py --out DIR [--waivers FILE]

Run it with the interpreter parsedatetime is installed in. It reports only: it
exits 0 whatever it finds (1 only when it cannot run). Each difference has a
stable key "locale:field:value", and is waived (an entry in icu-waivers.toml
with a reason) or new. See notes/ICU.md for the process.

What is compared, for each bundled locale:

  months, shortMonths, weekdays, shortWeekdays
      an ICU name that none of our alternatives (the "a|b" in the data) match
  usesMeridian, uses24, dp_order, dateSep, timeSep
      a structural difference from the ICU short date and time patterns
  meridian
      the ICU AM and PM strings, for a locale that uses a 12-hour clock
  numbers
      a number ICU spells out (0 to 99) that we do not read, or read as
      another value
  relative
      a phrase of ICU's relative date formatter ("tomorrow", "next week",
      "in 3 days", "3 days ago", "in 2 hours") that we do not read as what it
      means. This runs our parser on ICU's wording: a failure means that
      wording is not read, not that the language is not supported, because
      there are usually other ways to say the same.

Names are compared in lower case without a trailing period, as parsedatetime
reads them. Alternatives we have that ICU does not are not reported: they are
deliberate (unaccented spellings, abbreviations).
"""

import argparse
import datetime
import fnmatch
import itertools
import json
import sys
from pathlib import Path

import tomllib

import parsedatetime as pdt
from parsedatetime.pdt_locales import load_locale, locales
from parsedatetime.pdt_locales.icu import get_icu, pyicu


def norm(name):
    return name.lower().replace("\u00ad", "").rstrip(".").strip()


def alternatives(entry):
    return {norm(a) for a in entry.split("|")}


def name_findings(locale, field, ours, theirs):
    for index, (mine, icu_name) in enumerate(zip(ours, theirs, strict=False), 1):
        icu_name = norm(icu_name)
        if icu_name and icu_name not in alternatives(mine):
            yield {
                "key": "%s:%s:%s" % (locale, field, icu_name),
                "detail": "ICU name for item %d; ours is %r" % (index, mine),
            }


def findings_for(locale):
    ours = load_locale(locale)
    icu = get_icu(locale)
    symbols = icu.symbols

    months = [m for m in symbols.getMonths() if m][:12]
    short_months = [m for m in symbols.getShortMonths() if m][:12]
    # ICU lists Sunday first and a blank at the start; we start on Monday
    weekdays = [w for w in symbols.getWeekdays() if w]
    short_weekdays = [w for w in symbols.getShortWeekdays() if w]
    weekdays = weekdays[1:] + weekdays[:1]
    short_weekdays = short_weekdays[1:] + short_weekdays[:1]

    for field, mine, theirs in (
        ("months", ours.Months, months),
        ("shortMonths", ours.shortMonths, short_months),
        ("weekdays", ours.Weekdays, weekdays),
        ("shortWeekdays", ours.shortWeekdays, short_weekdays),
    ):
        yield from name_findings(locale, field, mine, theirs)

    for field in ("usesMeridian", "uses24"):
        if getattr(ours, field) != getattr(icu, field):
            yield {
                "key": "%s:%s:%s" % (locale, field, getattr(icu, field)),
                "detail": "ours is %s" % getattr(ours, field),
            }
    if list(ours.dp_order) != list(icu.dp_order):
        yield {
            "key": "%s:dp_order:%s" % (locale, "".join(icu.dp_order)),
            "detail": "ours is %s" % "".join(ours.dp_order),
        }
    for field in ("dateSep", "timeSep"):
        ours_seps = {s.replace("\\", "") for s in getattr(ours, field)}
        for sep in getattr(icu, field):
            if sep not in ours_seps:
                yield {
                    "key": "%s:%s:%s" % (locale, field, sep),
                    "detail": "ours is %s" % sorted(ours_seps),
                }
    if icu.usesMeridian:
        have = {norm(m) for m in ours.meridian}
        for sign in icu.meridian:
            if norm(sign) not in have:
                yield {
                    "key": "%s:meridian:%s" % (locale, norm(sign)),
                    "detail": "ours is %s" % list(ours.meridian),
                }

    spell = pyicu.RuleBasedNumberFormat(
        pyicu.URBNFRuleSetTag.SPELLOUT, pyicu.Locale(locale)
    )
    ptc = pdt.Constants(locale, usePyICU=False)
    for value in range(100):
        word = norm(spell.format(value))
        known = ptc._numberValue(word)
        if known is None:
            yield {
                "key": "%s:numbers:%s" % (locale, word),
                "detail": "ICU spells %d; we do not read it" % value,
            }
        elif known != value:
            yield {
                "key": "%s:numbers:%s" % (locale, word),
                "detail": "ICU spells %d; we read %r as %d" % (value, word, known),
            }


# a Monday, so that "next week" and "last week" are seven days away
SOURCE = datetime.datetime(2026, 12, 28, 10, 0, 0)


def relative_cases(formatter):
    """Yield (label, ICU text, expected date or None for a time of day)."""
    units, direction, absolute = (
        pyicu.URelativeDateTimeUnit,
        pyicu.UDateDirection,
        pyicu.UDateAbsoluteUnit,
    )

    def day(n):
        return (SOURCE + datetime.timedelta(days=n)).date()

    # the words ("tomorrow") take the absolute units, the numbers the others
    for label, way, unit, n in (
        ("yesterday", direction.LAST, absolute.DAY, -1),
        ("today", direction.THIS, absolute.DAY, 0),
        ("tomorrow", direction.NEXT, absolute.DAY, 1),
        ("day after tomorrow", direction.NEXT_2, absolute.DAY, 2),
        ("day before yesterday", direction.LAST_2, absolute.DAY, -2),
        ("next week", direction.NEXT, absolute.WEEK, 7),
        ("last week", direction.LAST, absolute.WEEK, -7),
    ):
        yield label, formatter.format(way, unit), day(n)
    for count in (3, 10):
        for label, unit, days in (("days", units.DAY, 1), ("weeks", units.WEEK, 7)):
            yield (
                "in %d %s" % (count, label),
                formatter.formatNumeric(count, unit),
                day(count * days),
            )
            yield (
                "%d %s ago" % (count, label),
                formatter.formatNumeric(-count, unit),
                day(-count * days),
            )
    yield "in 2 hours", formatter.formatNumeric(2, units.HOUR), None
    yield "2 hours ago", formatter.formatNumeric(-2, units.HOUR), None


def relative_findings(locale):
    formatter = pyicu.RelativeDateTimeFormatter(pyicu.Locale(locale))
    cal = pdt.Calendar(pdt.Constants(locale, usePyICU=False))
    for label, text, expected in relative_cases(formatter):
        text = text.lower()
        if not text:
            # ICU has no word for it in this language ("day after tomorrow")
            continue
        result, context = cal.parse(text, SOURCE)
        got = datetime.datetime(*result[:6])
        if expected is None:
            hours = 2 if label.startswith("in ") else -2
            ok = got == SOURCE + datetime.timedelta(hours=hours)
        else:
            ok = got.date() == expected
        if not (context.accuracy and ok):
            yield {
                "key": "%s:relative:%s" % (locale, label),
                "detail": "ICU says %r; we read it as %s"
                % (text, got.isoformat(sep=" ", timespec="minutes")),
            }


def read_waivers(path):
    if not path or not Path(path).exists():
        return []
    entries = tomllib.loads(Path(path).read_text("utf-8")).get("waiver", [])
    for entry in entries:
        if not entry.get("key") or not entry.get("reason"):
            sys.exit("%s: every waiver needs a key and a reason" % path)
    return entries


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--out", required=True)
    ap.add_argument("--waivers")
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").unlink(missing_ok=True)

    if pyicu is None:
        print("PyICU is not installed: the ICU drift check did not run")
        (out / "result.json").write_text(
            json.dumps(
                {
                    "check": out.name,
                    "passed": True,
                    "skipped": True,
                    "failures": 0,
                    "info": "PyICU is not installed",
                },
                indent=1,
            ),
            encoding="utf-8",
        )
        return 0

    waivers = read_waivers(args.waivers)
    used = set()
    rows = []
    for locale in locales:
        for found in itertools.chain(findings_for(locale), relative_findings(locale)):
            waiver = next(
                (w for w in waivers if fnmatch.fnmatchcase(found["key"], w["key"])),
                None,
            )
            if waiver:
                used.add(waiver["key"])
            rows.append(
                dict(found, locale=locale, waived=waiver["reason"] if waiver else None)
            )
    new = [r for r in rows if not r["waived"]]
    stale = [w["key"] for w in waivers if w["key"] not in used]

    version = "parsedatetime %s, ICU %s, PyICU %s" % (
        pdt.__version__,
        pyicu.ICU_VERSION,
        pyicu.VERSION,
    )
    print(version)
    for locale in locales:
        mine = [r for r in rows if r["locale"] == locale]
        fields = {}
        for r in mine:
            field = r["key"].split(":")[1]
            fields[field] = fields.get(field, 0) + 1
        print(
            "%-6s %4d differences  (%d waived)  %s"
            % (
                locale,
                len(mine),
                sum(1 for r in mine if r["waived"]),
                ", ".join("%s %d" % item for item in sorted(fields.items())),
            )
        )
    for key in stale:
        print("waiver no longer matches a difference: %s" % key)
    print("%d new differences, details in %s" % (len(new), out / "differences.jsonl"))
    (out / "differences.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
        encoding="utf-8",
    )
    (out / "result.json").write_text(
        json.dumps(
            {
                "check": out.name,
                "passed": True,
                "failures": 0,
                "info": "%d new, %d waived, %d stale waivers (%s)"
                % (len(new), len(rows) - len(new), len(stale), version),
                "new": len(new),
                "waived": len(rows) - len(new),
                "stale": len(stale),
                "details": "differences.jsonl",
            },
            indent=1,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
