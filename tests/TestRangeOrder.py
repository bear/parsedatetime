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
