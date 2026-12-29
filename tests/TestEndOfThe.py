# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test "end of the month", which is the same as "end of month"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 30)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("end of the month", datetime(2026, 12, 31, 9)),
        ("end of the month at 5pm", datetime(2026, 12, 31, 17)),
        ("5pm on the end of the month", datetime(2026, 12, 31, 17)),
        ("2 days before end of the month", datetime(2026, 12, 29, 9)),
        ("end of the week", datetime(2026, 12, 25, 17)),
        ("End of the Week at noon", datetime(2026, 12, 25, 12)),
        ("end of the next week", datetime(2027, 1, 1, 17)),
        ("end of the last month", datetime(2026, 11, 30, 9)),
        ("end of the next year", datetime(2027, 12, 31, 9)),
        ("end of the year", datetime(2026, 12, 31, 10, 30)),
        ("end of the day", datetime(2026, 12, 23, 17)),
        ("end of the day tomorrow", datetime(2026, 12, 24, 17)),
        ("friday end of the day", datetime(2026, 12, 25, 17)),
    ],
)
def test_end_of_the(text, expected):
    cal = pdt.Calendar()
    result, context = cal.parseDT(text, SOURCE)
    assert result == expected
    assert context == cal.parseDT(text.replace(" the ", " "), SOURCE)[1]

    assert cal.nlp(text, SOURCE) == ((expected, context, 0, len(text), text),)


def test_end_of_the_in_a_sentence():
    text = "Send me the report by the end of the week, or call me tomorrow."
    found = pdt.Calendar().nlp(text, SOURCE)
    assert [(match[0], match[4]) for match in found] == [
        (datetime(2026, 12, 25, 17), "end of the week"),
        (datetime(2026, 12, 24, 9), "tomorrow"),
    ]


@pytest.mark.parametrize(
    "text",
    [
        "end of the meeting",
        "end of the weekend",
        "end of the days",
        "end of the week after next",
        "end  of the day",
    ],
)
def test_end_of_something_else(text):
    cal = pdt.Calendar()
    assert not cal.parseDT(text, SOURCE)[1].hasDateOrTime
    assert not cal.nlp(text, SOURCE)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("end of the month of march", datetime(2027, 3, 31, 10, 30)),
        ("end of the day after tomorrow", datetime(2026, 12, 25, 9)),
    ],
)
def test_date_after_the_unit(text, expected):
    assert pdt.Calendar().parseDT(text, SOURCE)[0] == expected
