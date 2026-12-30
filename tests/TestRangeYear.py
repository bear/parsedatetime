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
    "text",
    [
        "jan 5 - 8, 2028",
        "jan 5 - 8,2028",
        "01/05 - 01/08/2028",
        "jan 5-8 2028",
        "january 5th - 8th, 2028",
    ],
)
def test_year_after_the_last_day_applies_to_both_days(text):
    assert ranges(text) == (
        datetime(2028, 1, 5, 14, 30, 15),
        datetime(2028, 1, 8, 14, 30, 15),
        1,
    )


def test_time_after_the_range():
    assert ranges("jan 5 - 8, 2028 at 5pm") == (
        datetime(2028, 1, 5, 17),
        datetime(2028, 1, 8, 17),
        1,
    )


@pytest.mark.parametrize(
    "text",
    [
        "dec 28 - jan 5, 2028",
        "12/28 - 1/5/2028",
        "12/28/27 - 1/5",
        "dec 28, 2027 - jan 5",
        "dec 28,2027 - jan 5",
        "28 december - 5 january 2028",
    ],
)
def test_one_year_given_across_new_year(text):
    assert ranges(text) == (
        datetime(2027, 12, 28, 14, 30, 15),
        datetime(2028, 1, 5, 14, 30, 15),
        1,
    )


@pytest.mark.parametrize(
    "text, start, end",
    [
        ("feb 29 - mar 1", (2028, 2, 29), (2028, 3, 1)),
        ("02/29 - 03/01", (2028, 2, 29), (2028, 3, 1)),
        ("feb 28 - 29", (2028, 2, 28), (2028, 2, 29)),
        ("dec 31 - feb 29", (2027, 12, 31), (2028, 2, 29)),
        ("feb 29 - jan 2", (2028, 2, 29), (2029, 1, 2)),
        ("feb 29, 2028 - mar 1, 2030", (2028, 2, 29), (2030, 3, 1)),
    ],
)
def test_leap_day_in_date_range(text, start, end):
    source = SOURCE.timetuple()[:8] + (0,)
    assert pdt.Calendar().evalRanges(text, source) == (
        datetime(*start, 14, 30, 15).timetuple()[:8] + (0,),
        datetime(*end, 14, 30, 15).timetuple()[:8] + (0,),
        1,
    )


@pytest.mark.parametrize(
    "text, source, start, end",
    [
        ("feb 29 - mar 2", (2028, 3, 1), (2028, 2, 29), (2028, 3, 2)),
        ("02/29 - 03/02", (2028, 3, 2), (2028, 2, 29), (2028, 3, 2)),
        ("feb 29 - jan 2", (2029, 1, 1), (2028, 2, 29), (2029, 1, 2)),
        ("feb 29 - mar 2", (2028, 3, 3), (2032, 2, 29), (2032, 3, 2)),
    ],
)
def test_range_starting_on_leap_day_in_progress(text, source, start, end):
    reference = datetime(*source, 14, 30, 15).timetuple()
    left, right, flag = pdt.Calendar().evalRanges(text, reference)
    assert (left[:3], right[:3], flag) == (start, end, 1)


def test_infer_year_before_validating_leap_day():
    assert ranges("feb 29 - jan 2, 2029") == (
        datetime(2028, 2, 29, 14, 30, 15),
        datetime(2029, 1, 2, 14, 30, 15),
        1,
    )


def test_numeric_range_leap_day_with_day_first_dates():
    cal = pdt.Calendar(pdt.Constants("en_AU", usePyICU=False))
    start, end, flag = cal.evalRanges("29/02 - 02/01/2029", SOURCE.timetuple())
    assert (start[:3], end[:3], flag) == ((2028, 2, 29), (2029, 1, 2), 1)


def test_numeric_range_keeps_two_explicit_years():
    assert ranges("12/28/2024 - 1/5/2028") == (
        datetime(2024, 12, 28, 14, 30, 15),
        datetime(2028, 1, 5, 14, 30, 15),
        1,
    )


@pytest.mark.parametrize(
    "text",
    [
        "2027-01-02 5pm - 6pm",
        "5pm-6pm, 2027-01-02",
        "1-2-2027 5-6pm",
        "2-Jan-2027 17:00 - 18:00",
        "5pm - 6pm on 2-Jan-27",
    ],
)
def test_time_range_keeps_a_date_with_hyphens(text):
    assert ranges(text) == (
        datetime(2027, 1, 2, 17),
        datetime(2027, 1, 2, 18),
        2,
    )


def test_time_range_keeps_a_weekday_with_a_hyphen():
    cal = pdt.Calendar(pdt.Constants("pt_BR", usePyICU=False))
    start, end, flag = cal.evalRanges("terça-feira 17:00 - 18:00", SOURCE.timetuple())
    assert (start[:4], end[:4], flag) == ((2026, 12, 29, 17), (2026, 12, 29, 18), 2)


@pytest.mark.parametrize("text", ["25-Dec-2027", "due 25-Dec-27", "Dec-2027"])
def test_one_date_with_hyphens_is_not_a_range(text):
    assert ranges(text) == (SOURCE, SOURCE, 0)


def test_days_after_a_number_and_a_hyphen_are_a_range():
    assert ranges("room 12 - dec 25-28") == (
        datetime(2026, 12, 25, 14, 30, 15),
        datetime(2026, 12, 28, 14, 30, 15),
        1,
    )


@pytest.mark.parametrize(
    "text, start, end",
    [
        (
            "jan 5, 2028 - 8",
            datetime(2028, 1, 5, 14, 30, 15),
            datetime(2028, 1, 8, 14, 30, 15),
        ),
        (
            "dec 5, 2028 - 8",
            datetime(2028, 12, 5, 14, 30, 15),
            datetime(2028, 12, 8, 14, 30, 15),
        ),
        (
            "feb 28, 2028 - 29",
            datetime(2028, 2, 28, 14, 30, 15),
            datetime(2028, 2, 29, 14, 30, 15),
        ),
    ],
)
def test_year_after_the_first_day_applies_to_both_days(text, start, end):
    assert ranges(text) == (start, end, 1)


def test_same_month_range_keeps_two_explicit_years():
    assert ranges("jan 5, 2028 - 8, 2029") == (
        datetime(2028, 1, 5, 14, 30, 15),
        datetime(2029, 1, 8, 14, 30, 15),
        1,
    )
