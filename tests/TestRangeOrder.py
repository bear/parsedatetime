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
    "text, start, end",
    [
        (
            "dec 20 - dec 28",
            datetime(2026, 12, 20, 14, 30, 15),
            datetime(2026, 12, 28, 14, 30, 15),
        ),
        (
            "dec 20 - jan 5",
            datetime(2026, 12, 20, 14, 30, 15),
            datetime(2027, 1, 5, 14, 30, 15),
        ),
        (
            "20 - 28 december",
            datetime(2026, 12, 20, 14, 30, 15),
            datetime(2026, 12, 28, 14, 30, 15),
        ),
        (
            "dec 20 - 28",
            datetime(2026, 12, 20, 14, 30, 15),
            datetime(2026, 12, 28, 14, 30, 15),
        ),
        (
            "12/20 - 12/28",
            datetime(2026, 12, 20, 14, 30, 15),
            datetime(2026, 12, 28, 14, 30, 15),
        ),
        (
            "nov 5 - nov 8",
            datetime(2027, 11, 5, 14, 30, 15),
            datetime(2027, 11, 8, 14, 30, 15),
        ),
    ],
)
def test_date_range_that_has_already_started(text, start, end):
    assert ranges(text) == (start, end, 1)


@pytest.mark.parametrize(
    "text, start, end",
    [
        ("10pm - 2am", datetime(2026, 12, 23, 22), datetime(2026, 12, 24, 2)),
        ("22:00 - 6:00", datetime(2026, 12, 23, 22), datetime(2026, 12, 24, 6)),
        ("friday 10pm - 2am", datetime(2026, 12, 25, 22), datetime(2026, 12, 26, 2)),
        ("9am - 5pm", datetime(2026, 12, 23, 9), datetime(2026, 12, 23, 17)),
    ],
)
def test_time_range_past_midnight(text, start, end):
    assert ranges(text) == (start, end, 2)


def test_explicit_years_are_kept():
    assert ranges("dec 20, 2027 - dec 28, 2026")[:2] == (
        datetime(2027, 12, 20, 14, 30, 15),
        datetime(2026, 12, 28, 14, 30, 15),
    )


@pytest.mark.parametrize(
    "locale, text",
    [
        ("en_US", "2027-01-02 - 2027-01-05"),
        ("en_US", "away (2027-01-02 - 2027-01-05), back later"),
        ("en_US", "1-2-2027 - 1-5-2027"),
        ("en_US", "1-2-27 - 1-5-27"),
        ("en_US", "2-Jan-2027 - 5-Jan-2027"),
        ("en_AU", "2-1-2027 - 5-1-2027"),
        ("de_DE", "2-Januar-2027 - 5-Januar-2027"),
        ("pt_BR", "2027-01-02 - 2027-01-05"),
    ],
)
def test_range_of_dates_with_hyphens(locale, text):
    cal = pdt.Calendar(pdt.Constants(locale, usePyICU=False))
    start, end, flag = cal.evalRanges(text, SOURCE.timetuple())
    assert (start[:3], end[:3], flag) == ((2027, 1, 2), (2027, 1, 5), 1)


@pytest.mark.parametrize(
    "text", ["2027-13-45 - 2027-14-50", "555-12-3456 - 555-12-3457", "2027-01-02"]
)
def test_numbers_with_hyphens_are_not_a_range(text):
    assert ranges(text) == (SOURCE, SOURCE, 0)


def test_first_of_two_ranges_of_dates_with_hyphens():
    assert ranges("1-2-2027 - 1-5-2027, 2-2-2027 - 2-5-2027") == (
        datetime(2027, 1, 2, 14, 30, 15),
        datetime(2027, 1, 5, 14, 30, 15),
        1,
    )


@pytest.mark.parametrize(
    "text",
    [
        "1-1-2027 - 1-5-2027 - 1-9-2027",
        "1-1-2027 - " * 20,
        # too long for parse()
        "1-1-2027 - " * 120,
        "1-1-2027 - 1-5-2027, " * 60,
        "1-1-2027 - 1-5-2027 " + "word " * 300,
    ],
)
def test_many_dates_with_hyphens_are_not_a_range(text):
    assert ranges(text) == (SOURCE, SOURCE, 0)
