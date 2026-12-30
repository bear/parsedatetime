# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test dates with a month name written with hyphens, as in "25-Dec-2026"
"""

from datetime import datetime

import pytest

from parsedatetime import Calendar

SOURCE = datetime(2026, 12, 23, 10, 30, 15)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("25-Dec-2026", datetime(2026, 12, 25, 10, 30, 15)),
        ("5-january-2028", datetime(2028, 1, 5, 10, 30, 15)),
        ("05-Jan-28", datetime(2028, 1, 5, 10, 30, 15)),
        ("Fri, 25-Dec-2026", datetime(2026, 12, 25, 10, 30, 15)),
        ("Fri, 3rd 25-Dec-2026", datetime(2026, 12, 25, 10, 30, 15)),
        ("25-Dec-2027 14:30", datetime(2027, 12, 25, 14, 30)),
        ("2:30 pm 25-Dec-2027", datetime(2027, 12, 25, 14, 30)),
        ("2 days after 25-Dec-2027", datetime(2027, 12, 27, 10, 30, 15)),
    ],
)
def test_parse(text, expected):
    result, _ = Calendar().parseDT(text, sourceTime=SOURCE)
    assert result == expected


def test_nlp():
    text = "Paid on 25-Dec-2027 at 14:30, due 5-Jan-2028."
    matches = Calendar().nlp(text, sourceTime=SOURCE)
    assert [(match[0], match[4].strip()) for match in matches] == [
        (datetime(2027, 12, 25, 14, 30), "on 25-Dec-2027 at 14:30"),
        (datetime(2028, 1, 5, 10, 30, 15), "5-Jan-2028"),
    ]


@pytest.mark.parametrize(
    "text",
    ["12 25-Dec-2026", "Order 12 25-Dec-2026 delivered", "Room 3 25-Dec-26"],
)
def test_number_before_the_date(text):
    calendar = Calendar()
    expected = datetime(2026, 12, 25, 10, 30, 15)

    result, _ = calendar.parseDT(text, sourceTime=SOURCE)
    assert result == expected
    matches = calendar.nlp(text, sourceTime=SOURCE)
    assert [match[0] for match in matches] == [expected]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("25-Dec-2027 a party", datetime(2027, 12, 25, 10, 30, 15)),
        ("25-Dec-12 a party", datetime(2012, 12, 25, 10, 30, 15)),
        ("Dec 25, 2027 a party", datetime(2027, 12, 25, 10, 30, 15)),
        ("Dec 25 2027 a party", datetime(2027, 12, 25, 10, 30, 15)),
        ("at 1730 25-Dec-2027", datetime(2027, 12, 25, 17, 30)),
        # these are still times
        ("Dec 25 11a", datetime(2026, 12, 25, 11, 0)),
        ("Dec 25 1130 a", datetime(2026, 12, 25, 11, 30)),
        ("Dec 25 12pm", datetime(2026, 12, 25, 12, 0)),
    ],
)
def test_words_and_times_around_the_date(text, expected):
    result, _ = Calendar().parseDT(text, sourceTime=SOURCE)
    assert result == expected


def test_nlp_time_before_the_date():
    text = "at 1730 25-Dec-2027"
    (match,) = Calendar().nlp(text, sourceTime=SOURCE)
    assert (match[0], match[4]) == (datetime(2027, 12, 25, 17, 30), text)


@pytest.mark.parametrize("text", ["25-Dec-2027T10:00", "31-Feb-2027", "3-may be late"])
def test_not_a_date(text):
    result, context = Calendar().parseDT(text, sourceTime=SOURCE)
    assert result == SOURCE
    assert not context.hasDateOrTime


def test_day_out_of_range_does_not_raise():
    _, context = Calendar().parseDT("32-Dec-2027", sourceTime=SOURCE)
    assert not context.hasDate


def test_hyphen_between_dates_is_a_range():
    start, end, found = Calendar().evalRanges("dec 25-jan 5", SOURCE.timetuple())
    assert found
    assert start[:3] == (2026, 12, 25)
    assert end[:3] == (2027, 1, 5)
