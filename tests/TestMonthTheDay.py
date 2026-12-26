# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test a day written after the month with "the", as in "July the 4th"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("July the 4th", datetime(2027, 7, 4, 14, 30, 15)),
        ("Aug the 28th", datetime(2027, 8, 28, 14, 30, 15)),
        ("March the 3rd, 2030", datetime(2030, 3, 3, 14, 30, 15)),
        ("Friday, May the 1st 2026", datetime(2026, 5, 1, 14, 30, 15)),
        ("July the 4th at 5pm", datetime(2027, 7, 4, 17)),
        ("noon on December the 25th, 2027", datetime(2027, 12, 25, 12)),
        ("2 days before July the 4th", datetime(2027, 7, 2, 14, 30, 15)),
    ],
)
def test_month_the_day(text, expected):
    result, context = pdt.Calendar().parseDT(text, SOURCE)

    assert result == expected
    assert context.hasDate


def test_nlp_includes_the_day():
    (match,) = pdt.Calendar().nlp("Closed July the 4th, 2030 all day", SOURCE)

    assert match[0] == datetime(2030, 7, 4, 14, 30, 15)
    assert match[4].strip() == "July the 4th, 2030"


@pytest.mark.parametrize(
    "text",
    [
        "in July the 2nd week",
        "July the 32nd",
        "July the 4 of us",
    ],
)
def test_not_a_day_of_the_month(text):
    result, _ = pdt.Calendar().parseDT(text, SOURCE)

    assert result == datetime(2027, 7, 1, 14, 30, 15)
