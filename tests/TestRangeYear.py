from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


def ranges(text):
    start, end, flag = pdt.Calendar().evalRanges(text, SOURCE.timetuple())
    return datetime(*start[:6]), datetime(*end[:6]), flag


@pytest.mark.parametrize('text', [
    'jan 5 - 8, 2028',
    'jan 5-8 2028',
    'january 5th - 8th, 2028',
])
def test_year_after_the_last_day_applies_to_both_days(text):
    assert ranges(text) == (datetime(2028, 1, 5, 14, 30, 15), datetime(2028, 1, 8, 14, 30, 15), 1)


def test_time_after_the_range():
    assert ranges('jan 5 - 8, 2028 at 5pm') == (datetime(2028, 1, 5, 17), datetime(2028, 1, 8, 17), 1)
