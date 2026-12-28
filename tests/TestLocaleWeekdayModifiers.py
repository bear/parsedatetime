# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
"next" and "last" before a weekday pick the same week in every locale, and day
words that start with a modifier, such as "après-demain", are read as a whole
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


@pytest.mark.parametrize(
    "locale, text, expected",
    [
        ("fr_FR", "Après-demain", datetime(2026, 12, 27, 9)),
        ("fr_FR", "après demain", datetime(2026, 12, 27, 9)),
        ("fr_FR", "apres-demain à 15h", datetime(2026, 12, 27, 15)),
        ("fr_FR", "15:00 après-demain", datetime(2026, 12, 27, 15)),
        ("fr_FR", "avant-hier", datetime(2026, 12, 23, 9)),
        ("fr_FR", "avant hier", datetime(2026, 12, 23, 9)),
        ("fr_FR", "cet après-midi", datetime(2026, 12, 25, 13)),
        ("fr_FR", "demain après-midi", datetime(2026, 12, 26, 13)),
        ("nl_NL", "eergisteren", datetime(2026, 12, 23, 9)),
        ("nl_NL", "eergisteren 15:00", datetime(2026, 12, 23, 15)),
        # the day word wins over a weekday, as "gisteren" does
        ("nl_NL", "gisteren maandag", datetime(2026, 12, 24, 9)),
        ("nl_NL", "eergisteren maandag", datetime(2026, 12, 23, 9)),
        # behind a duration it is a modifier
        ("fr_FR", "2 jours après demain", datetime(2026, 12, 28, 9)),
        ("fr_FR", "3 heures après-midi", datetime(2026, 12, 25, 15)),
        ("fr_FR", "à 3 heures de l'après-midi", datetime(2026, 12, 25, 15)),
        ("fr_FR", "après 2 jours", datetime(2026, 12, 27, 9)),
    ],
)
def test_day_word_that_starts_with_a_modifier(locale, text, expected):
    cal = pdt.Calendar(pdt.Constants(locale, usePyICU=False))
    result, _ = cal.parseDT(text, sourceTime=SOURCE)
    assert result == expected


@pytest.mark.parametrize(
    "locale, text",
    [
        ("fr_FR", "après-demain"),
        ("fr_FR", "avant-hier soir"),
        ("fr_FR", "lundi après-midi"),
        ("fr_FR", "3 heures après-midi"),
        ("nl_NL", "eergisteren"),
    ],
)
def test_nlp_matches_the_whole_day_word(locale, text):
    cal = pdt.Calendar(pdt.Constants(locale, usePyICU=False))
    (match,) = cal.nlp(text, sourceTime=SOURCE)
    assert (match[0], match[4]) == (cal.parseDT(text, sourceTime=SOURCE)[0], text)
