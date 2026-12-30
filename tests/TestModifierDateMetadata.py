# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


@pytest.mark.parametrize(
    "phrase, expected",
    [
        ("next year", datetime(2027, 1, 1, 9)),
        ("last year", datetime(2025, 1, 1, 9)),
        ("end of month", datetime(2026, 12, 31, 9)),
        ("this month", datetime(2026, 12, 31, 9)),
        ("end of year", datetime(2026, 12, 31, 14, 30, 15)),
        ("eom", datetime(2026, 12, 31, 9)),
        ("eoy", datetime(2026, 12, 31, 9)),
    ],
)
def test_weekday_and_day_of_year_match_the_date(phrase, expected):
    result, _ = pdt.Calendar().parse(phrase, SOURCE)

    assert result[:8] == expected.timetuple()[:8]


@pytest.mark.parametrize(
    "locale, phrase, expected",
    [
        ("en_US", "5pm next meeting", datetime(2026, 12, 23, 17)),
        ("en_US", "meet me at 5pm next door", datetime(2026, 12, 23, 17)),
        ("en_US", "5pm after the meeting", datetime(2026, 12, 23, 17)),
        ("en_US", "5pm before dinner", datetime(2026, 12, 23, 17)),
        ("en_US", "5pm from tomorrow", datetime(2026, 12, 24, 17)),
        ("en_US", "May 5 at 5pm last call", datetime(2027, 5, 5, 17)),
        ("en_US", "May 5 last call", datetime(2027, 5, 5, 10, 20, 30)),
        ("en_US", "5 May next meeting", datetime(2027, 5, 5, 10, 20, 30)),
        ("en_US", "5/6 last call", datetime(2027, 5, 6, 10, 20, 30)),
        ("en_US", "5/6/2027 last call", datetime(2027, 5, 6, 10, 20, 30)),
        ("de_DE", "17:00 nächste Sitzung", datetime(2026, 12, 23, 17)),
        ("de_DE", "5. Mai letzter Termin", datetime(2027, 5, 5, 10, 20, 30)),
        ("fr_FR", "17h prochain appel", datetime(2026, 12, 23, 17)),
        ("nl_NL", "17:00 volgende vergadering", datetime(2026, 12, 23, 17)),
    ],
)
def test_date_or_time_before_a_modifier(locale, phrase, expected):
    calendar = pdt.Calendar(pdt.Constants(locale, usePyICU=False))
    result, _ = calendar.parseDT(phrase, datetime(2026, 12, 23, 10, 20, 30))

    assert result == expected


@pytest.mark.parametrize(
    "phrase, expected",
    [
        ("2 hours last call", datetime(2026, 12, 23, 8, 20, 30)),
        ("2 hours before 5pm", datetime(2026, 12, 23, 15)),
        ("2 days before May 5", datetime(2027, 5, 3, 10, 20, 30)),
        ("5 minutes ago meeting", datetime(2026, 12, 23, 10, 15, 30)),
    ],
)
def test_quantity_before_a_modifier(phrase, expected):
    result, _ = pdt.Calendar().parseDT(phrase, datetime(2026, 12, 23, 10, 20, 30))

    assert result == expected
