# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

import time
from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


def ranges(text):
    start, end, flag = pdt.Calendar().evalRanges(text, SOURCE.timetuple())
    return datetime(*start[:6]), datetime(*end[:6]), flag


@pytest.mark.parametrize(
    "text", ["meeting 3pm - 5pm", "3pm - 5pm in room b", "closed 15:00 - 17:00"]
)
def test_time_range_with_other_text(text):
    assert ranges(text) == (datetime(2026, 12, 23, 15), datetime(2026, 12, 23, 17), 2)


def test_date_range_with_other_text():
    assert ranges("holiday dec 25 - dec 28") == (
        datetime(2026, 12, 25, 14, 30, 15),
        datetime(2026, 12, 28, 14, 30, 15),
        1,
    )


@pytest.mark.parametrize(
    "text", ["hello world", "tomorrow", "3pm", "jan 5", "5 - apples", ""]
)
@pytest.mark.parametrize(
    "source", [SOURCE, SOURCE.timetuple(), tuple(SOURCE.timetuple())]
)
def test_text_without_a_range_returns_the_source_time(text, source):
    start, end, flag = pdt.Calendar().evalRanges(text, source)
    assert (datetime(*start[:6]), datetime(*end[:6]), flag) == (SOURCE, SOURCE, 0)


def test_text_without_a_range_or_source_returns_the_local_time():
    before = time.localtime()
    start, end, flag = pdt.Calendar().evalRanges("hello world")
    assert before[:6] <= start[:6] <= time.localtime()[:6]
    assert (end, flag) == (start, 0)


@pytest.mark.parametrize(
    "text",
    [
        "1/5 - 1/32",
        "1/32 - 1/5",
        "feb 30 - mar 2",
        "feb 28 - feb 30",
        "2026-01-05 - 2026-02-30",
        "2026-02-30 - 2026-03-02",
        "10:00 - 10:60",
        "10:60 - 11:00",
        "25:00 - 9am",
        "tomorrow 1/5 - 1/32",
        "tomorrow 25:00 - 9am",
    ],
)
@pytest.mark.parametrize(
    "source", [SOURCE, SOURCE.timetuple(), tuple(SOURCE.timetuple())]
)
def test_range_with_invalid_endpoint_returns_the_source_time(text, source):
    start, end, flag = pdt.Calendar().evalRanges(text, source)
    assert (datetime(*start[:6]), datetime(*end[:6]), flag) == (SOURCE, SOURCE, 0)


def test_range_with_invalid_endpoint_and_no_source_returns_the_local_time():
    before = time.localtime()
    start, end, flag = pdt.Calendar().evalRanges("1/5 - 1/32")
    assert before[:6] <= start[:6] <= time.localtime()[:6]
    assert (end, flag) == (start, 0)
