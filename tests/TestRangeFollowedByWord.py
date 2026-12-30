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
