# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
"next" and "last" before a weekday pick the same week in every locale
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

# a Friday
SOURCE = datetime(2026, 12, 25, 10)


@pytest.mark.parametrize(
    "locale, text, expected",
    [
        ("en_US", "previous Friday", datetime(2026, 12, 18, 9)),
        ("en_US", "prev Friday", datetime(2026, 12, 18, 9)),
        ("en_US", "5pm prev Friday", datetime(2026, 12, 18, 17)),
        ("de_DE", "nächster Montag", datetime(2026, 12, 28, 9)),
        ("de_DE", "letzter Freitag", datetime(2026, 12, 18, 9)),
        ("de_DE", "vorheriger Freitag", datetime(2026, 12, 18, 9)),
        ("de_DE", "vergangener Freitag", datetime(2026, 12, 18, 9)),
        ("nl_NL", "volgende maandag", datetime(2026, 12, 28, 9)),
        ("nl_NL", "vorige vrijdag", datetime(2026, 12, 18, 9)),
        ("nl_NL", "laatste vrijdag", datetime(2026, 12, 18, 9)),
        ("fr_FR", "prochain lundi", datetime(2026, 12, 28, 9)),
        ("fr_FR", "dernier vendredi", datetime(2026, 12, 18, 9)),
    ],
)
def test_modifier_before_weekday(locale, text, expected):
    cal = pdt.Calendar(pdt.Constants(locale, usePyICU=False))
    result, _ = cal.parseDT(text, sourceTime=SOURCE)
    assert result == expected


# the Russian modifiers are masculine, like Thursday, so start from a Monday
@pytest.mark.parametrize("text", ["последний четверг", "предыдущий четверг"])
def test_russian_modifier_before_weekday(text):
    cal = pdt.Calendar(pdt.Constants("ru_RU", usePyICU=False))
    result, _ = cal.parseDT(text, sourceTime=datetime(2026, 12, 21, 10))
    assert result == datetime(2026, 12, 17, 9)
