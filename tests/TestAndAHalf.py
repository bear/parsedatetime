# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Durations such as "an hour and a half" and "two and a half hours"
"""

from datetime import datetime

import pytest

from parsedatetime import Calendar

# a Friday
SOURCE = datetime(2026, 12, 25, 10)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("an hour and a half ago", datetime(2026, 12, 25, 8, 30)),
        ("a day and a half ago", datetime(2026, 12, 23, 22)),
        ("2 days and a half ago", datetime(2026, 12, 22, 22)),
        ("a week and a half ago", datetime(2026, 12, 14, 22)),
        ("a year and a half ago", datetime(2025, 6, 25, 10)),
        ("in an hour and a half", datetime(2026, 12, 25, 11, 30)),
        ("an hour and a half before noon", datetime(2026, 12, 25, 10, 30)),
        ("in 2 days and an hour and a half", datetime(2026, 12, 27, 11, 30)),
    ],
)
def test_and_a_half(text, expected):
    result, _ = Calendar().parseDT(text, sourceTime=SOURCE)
    assert result == expected
    matches = Calendar().nlp(text, sourceTime=SOURCE)
    assert [(match[0], match[4]) for match in matches] == [(expected, text)]


@pytest.mark.parametrize(
    "text, expected",
    [
        # the half belongs to what follows it
        ("1 day and a half hour ago", datetime(2026, 12, 26, 10)),
        ("1 day and a half an hour ago", datetime(2026, 12, 26, 9, 30)),
        ("in 1 hour and a half-day", datetime(2026, 12, 25, 11)),
    ],
)
def test_half_of_something_else_is_left_alone(text, expected):
    result, _ = Calendar().parseDT(text, sourceTime=SOURCE)
    assert result == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("two and a half hours", datetime(2026, 12, 25, 12, 30)),
        ("in 2 and a half hours", datetime(2026, 12, 25, 12, 30)),
        ("In Two And A Half Hours", datetime(2026, 12, 25, 12, 30)),
        ("one and a half days ago", datetime(2026, 12, 23, 22)),
        ("twenty-two and a half minutes ago", datetime(2026, 12, 25, 9, 37, 30)),
        ("two and a half years ago", datetime(2024, 6, 25, 10)),
        ("two and a half hours before noon", datetime(2026, 12, 25, 9, 30)),
        ("last two and a half hours", datetime(2026, 12, 25, 7, 30)),
        ("past two and a half hours", datetime(2026, 12, 25, 7, 30)),
        ("in 2 days and one and a half hours", datetime(2026, 12, 27, 11, 30)),
        ("in 1,000 and a half days", datetime(2029, 9, 20, 22)),
    ],
)
def test_number_and_a_half(text, expected):
    result, _ = Calendar().parseDT(text, sourceTime=SOURCE)
    assert result == expected
    matches = Calendar().nlp(text, sourceTime=SOURCE)
    assert [(match[0], match[4]) for match in matches] == [(expected, text)]


@pytest.mark.parametrize(
    "text, found, expected",
    [
        # "a half hour" is a duration of its own, so the 5 is still the day
        ("Jan 5 and a half hour later", "Jan 5", datetime(2027, 1, 5, 10)),
        ("5pm and a half hour later", "5pm", datetime(2026, 12, 25, 17)),
    ],
)
def test_half_before_a_singular_unit_is_left_alone(text, found, expected):
    result, _ = Calendar().parseDT(text, sourceTime=SOURCE)
    assert result == expected
    matches = Calendar().nlp(text, sourceTime=SOURCE)
    assert [(match[0], match[4]) for match in matches] == [(expected, found)]
