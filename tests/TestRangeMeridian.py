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
        ("6 - 8am", (6, 0), (8, 0)),
        ("8-10 AM", (8, 0), (10, 0)),
        ("6 - 8a", (6, 0), (8, 0)),
        ("3 - 5 a.m.", (3, 0), (5, 0)),
        ("6:30 - 8am", (6, 30), (8, 0)),
        ("12 - 2am", (0, 0), (2, 0)),
        ("3 - 5pm", (15, 0), (17, 0)),
        ("12 - 2pm", (12, 0), (14, 0)),
        ("10 - 2pm", (10, 0), (14, 0)),
        ("11 - 12pm", (11, 0), (12, 0)),
        ("9:30-5pm", (9, 30), (17, 0)),
        ("5:15 - 5:45pm", (17, 15), (17, 45)),
        ("5:15:30 - 5:15:10pm", (5, 15, 30), (17, 15, 10)),
        ("5:15:30 - 5:15pm", (5, 15, 30), (17, 15)),
        ("5:15:10 - 5:15:30pm", (17, 15, 10), (17, 15, 30)),
    ],
)
def test_start_without_a_meridian(text, start, end):
    assert ranges(text) == (
        datetime(2026, 12, 23, *start),
        datetime(2026, 12, 23, *end),
        2,
    )


@pytest.mark.parametrize(
    "text, start, end, flag",
    [
        ("1/2 - 5/2", (2027, 2, 1, 14, 30), (2027, 2, 5, 14, 30), 1),
        ("1/2/2028 - 5/2/2028", (2028, 2, 1, 14, 30), (2028, 2, 5, 14, 30), 1),
        ("28/12 - 5/1/2028", (2027, 12, 28, 14, 30), (2028, 1, 5, 14, 30), 1),
        ("10-12 mars 2028", (2028, 3, 10, 14, 30), (2028, 3, 12, 14, 30), 1),
        ("mars 3 - 5", (2027, 3, 3, 14, 30), (2027, 3, 5, 14, 30), 1),
        (
            "2 janvier 2028 - 5 janvier 2028",
            (2028, 1, 2, 14, 30),
            (2028, 1, 5, 14, 30),
            1,
        ),
        ("demain 17:00 - 18:30", (2026, 12, 24, 17, 0), (2026, 12, 24, 18, 30), 2),
        ("17h00-18h30", (2026, 12, 23, 17, 0), (2026, 12, 23, 18, 30), 2),
        ("5 - 8", (2026, 12, 23, 14, 30), (2026, 12, 23, 14, 30), 0),
    ],
)
def test_french_ranges_without_am_and_pm(text, start, end, flag):
    cal = pdt.Calendar(pdt.Constants("fr_FR", usePyICU=False))
    result = cal.evalRanges(text, SOURCE.timetuple())
    assert (result[0][:5], result[1][:5], result[2]) == (start, end, flag)
