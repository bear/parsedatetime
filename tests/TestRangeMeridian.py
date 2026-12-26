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
    ],
)
def test_start_without_a_meridian(text, start, end):
    assert ranges(text) == (
        datetime(2026, 12, 23, *start),
        datetime(2026, 12, 23, *end),
        2,
    )
