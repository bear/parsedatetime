# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Durations such as "an hour and a half"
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
