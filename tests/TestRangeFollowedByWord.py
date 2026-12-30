# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


def ranges(text):
    start, end, flag = pdt.Calendar().evalRanges(text, SOURCE.timetuple())
    return datetime(*start[:6]), datetime(*end[:6]), flag


@pytest.mark.parametrize(
    "text", ["3 - 5 apples", "2 - 4 people", "9:30 - 10 parts", "3a - 5 apples"]
)
def test_word_starting_with_a_or_p_is_not_a_meridian(text):
    assert ranges(text) == (SOURCE, SOURCE, 0)


def test_days_followed_by_a_time():
    assert ranges("march 3 - 13 at 5pm") == (
        datetime(2027, 3, 3, 17),
        datetime(2027, 3, 13, 17),
        1,
    )


@pytest.mark.parametrize("text", ["3p - 5p", "3 p.m. - 5 p.m.", "3 - 5 p.m.", "3-5pm"])
def test_meridian_still_ends_a_time_range(text):
    assert ranges(text) == (datetime(2026, 12, 23, 15), datetime(2026, 12, 23, 17), 2)


@pytest.mark.parametrize(
    "text, locale",
    [
        ("dec 28 - 17:00", "en_US"),
        ("28 dec 2026 - 17:00", "en_US"),
        ("28 dec - 5pm", "en_US"),
        ("28 dec - 5 p.m.", "en_US"),
        ("dec 28 - 3 hours", "en_US"),
        ("28. dezember - 17:00", "de_DE"),
        ("28 décembre - 17:00", "fr_FR"),
        ("28 décembre - 17h", "fr_FR"),
        ("28 de diciembre - 5 pm", "es"),
    ],
)
def test_a_time_or_duration_after_a_date_is_not_a_day(text, locale):
    calendar = pdt.Calendar(pdt.Constants(locale, usePyICU=False))
    start, end, flag = calendar.evalRanges(text, SOURCE.timetuple())
    assert (datetime(*start[:6]), datetime(*end[:6]), flag) == (SOURCE, SOURCE, 0)


@pytest.mark.parametrize(
    "text, locale",
    [
        ("dec 28 - 30 17:00", "en_US"),
        ("dec 28 - 30, 5pm", "en_US"),
        ("28 décembre - 30 à 17h", "fr_FR"),
    ],
)
def test_a_time_after_both_days(text, locale):
    calendar = pdt.Calendar(pdt.Constants(locale, usePyICU=False))
    start, end, flag = calendar.evalRanges(text, SOURCE.timetuple())
    assert (start[:5], end[:5], flag) == (
        (2026, 12, 28, 17, 0),
        (2026, 12, 30, 17, 0),
        1,
    )
