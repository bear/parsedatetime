# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
"1er mai", "5e januari", "1º de maio" and "5-го января" name the day
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 15)


def calendar(locale):
    return pdt.Calendar(pdt.Constants(locale, usePyICU=False))


@pytest.mark.parametrize(
    "locale, text, expected",
    [
        ("nl_NL", "5e januari", (2027, 1, 5)),
        ("nl_NL", "8ste januari", (2027, 1, 8)),
        ("nl_NL", "2de januari", (2027, 1, 2)),
        ("nl_NL", "20ste maart 2027", (2027, 3, 20)),
        ("nl_NL", "januari 5e", (2027, 1, 5)),
        ("fr_FR", "1er mai", (2027, 5, 1)),
        ("fr_FR", "2e mai", (2027, 5, 2)),
        ("fr_FR", "3ème mai 2028", (2028, 5, 3)),
        ("fr_FR", "lundi 1er mars", (2027, 3, 1)),
        ("es", "1º de enero de 2028", (2028, 1, 1)),
        ("es", "1.º de enero", (2027, 1, 1)),
        ("es", "1ro de enero", (2027, 1, 1)),
        ("es", "3rd enero", (2027, 1, 3)),
        ("pt_BR", "1º de janeiro", (2027, 1, 1)),
        ("pt_BR", "1o de janeiro de 2028", (2028, 1, 1)),
        ("ru_RU", "5-го января", (2027, 1, 5)),
        ("ru_RU", "5го января 2028", (2028, 1, 5)),
        ("ru_RU", "9-е мая", (2027, 5, 9)),
        ("ru_RU", "5ого января", (2027, 1, 5)),
    ],
)
def test_ordinal_day(locale, text, expected):
    cal = calendar(locale)
    result, context = cal.parseDT(text, SOURCE, version=pdt.VERSION_CONTEXT_STYLE)

    assert result == datetime(*expected, 10, 15)
    assert context.accuracy & pdt.pdtContext.ACU_DAY
    assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(result, text)]


@pytest.mark.parametrize(
    "locale, text, start, end",
    [
        ("fr_FR", "28 avril - 1er mai", (2027, 4, 28), (2027, 5, 1)),
        ("fr_FR", "1er août - 1er septembre", (2027, 8, 1), (2027, 9, 1)),
        ("fr_FR", "1er - 3 mai", (2027, 5, 1), (2027, 5, 3)),
        ("nl_NL", "5e januari - 8e januari", (2027, 1, 5), (2027, 1, 8)),
        ("nl_NL", "5e - 8e januari", (2027, 1, 5), (2027, 1, 8)),
        ("pt_BR", "28 de abril - 1º de maio", (2027, 4, 28), (2027, 5, 1)),
        ("ru_RU", "5-го января - 8 мая", (2027, 1, 5), (2027, 5, 8)),
        ("ru_RU", "5-го - 8-го января", (2027, 1, 5), (2027, 1, 8)),
    ],
)
def test_ordinal_days_in_a_range(locale, text, start, end):
    first, last, flag = calendar(locale).evalRanges(text, SOURCE.timetuple())

    assert (first[:3], last[:3], flag) == (start, end, 1)
