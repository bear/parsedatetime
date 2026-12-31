# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test "before", "after" and "from" in front of a named time such as "noon"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCES = [
    datetime(2026, 12, 23, 10, 20, 30),
    datetime(2026, 12, 31, 23, 59, 59),
    datetime(2027, 1, 1),
    datetime(2028, 2, 29, 10, 20, 30),
]


def calendar(locale):
    return pdt.Calendar(pdt.Constants(locale, usePyICU=False))


@pytest.mark.parametrize("source", SOURCES)
@pytest.mark.parametrize(
    "locale, phrase, hour",
    [
        ("en_US", "before noon", 12),
        ("en_US", "after lunch", 12),
        ("en_US", "after dinner", 19),
        ("en_US", "from tonight", 21),
        ("en_US", "after midnight", 0),
        ("fr_FR", "avant midi", 12),
        ("fr_FR", "depuis midi", 12),
        ("fr_FR", "après minuit", 0),
        ("nl_NL", "voor middernacht", 0),
        ("nl_NL", "vanaf vanavond", 21),
        ("nl_NL", "na lunch", 12),
    ],
)
def test_named_time_is_on_the_source_day(locale, phrase, hour, source):
    expected = source.replace(hour=hour, minute=0, second=0)
    result, context = calendar(locale).parseDT(phrase, source)

    assert result == expected
    assert context.hasTime and not context.hasDate
    # nlp() passes on only the words it matched, without the text around them
    (match,) = calendar(locale).nlp(f"xxx {phrase}", source)
    assert (match[0], match[4]) == (expected, phrase)


@pytest.mark.parametrize("phrase", ["vanaf morgen", "voor morgen", "na morgen"])
def test_dutch_morgen_is_tomorrow(phrase):
    result, context = calendar("nl_NL").parseDT(phrase, datetime(2026, 12, 31, 10))

    assert result == datetime(2027, 1, 1, 9)
    assert context.hasDate and not context.hasTime


@pytest.mark.parametrize(
    "locale, phrase, expected",
    [
        ("en_US", "last night", datetime(2026, 12, 31, 21)),
        ("en_US", "previous evening", datetime(2026, 12, 31, 18)),
        ("en_US", "next morning", datetime(2027, 1, 2, 6)),
        ("en_US", "5 hours before next noon", datetime(2027, 1, 2, 7)),
        ("fr_FR", "dernier soir", datetime(2026, 12, 31, 18)),
        ("nl_NL", "volgende avond", datetime(2027, 1, 2, 18)),
    ],
)
def test_last_and_next_still_change_the_day(locale, phrase, expected):
    result, _ = calendar(locale).parseDT(phrase, datetime(2027, 1, 1, 10, 20, 30))

    assert result == expected
