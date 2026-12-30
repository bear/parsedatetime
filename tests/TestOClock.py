# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test an hour written with "o'clock"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 3, 18, 10, 20, 30)

PHRASES = [
    ("5 o'clock", datetime(2026, 3, 18, 5)),
    ("11 o'clock pm", datetime(2026, 3, 18, 23)),
    ("12 o'clock a.m.", datetime(2026, 3, 18, 0)),
    ("five o'clock PM", datetime(2026, 3, 18, 17)),
    ("5 o\u2019clock pm", datetime(2026, 3, 18, 17)),
    ("5 oclock pm", datetime(2026, 3, 18, 17)),
    ("tomorrow at 11 o'clock pm", datetime(2026, 3, 19, 23)),
    ("August 5 at 5 o'clock pm", datetime(2026, 8, 5, 17)),
]


@pytest.mark.parametrize("locale", ["en_US", "en_AU", "en_GB"])
@pytest.mark.parametrize("text, expected", PHRASES)
def test_oclock(locale, text, expected):
    cal = pdt.Calendar(pdt.Constants(locale, usePyICU=False))
    result, context = cal.parseDT(text, SOURCE)

    assert result == expected
    assert context.hasTime


@pytest.mark.parametrize("text, expected", PHRASES)
def test_nlp_oclock(text, expected):
    sentence = f"Call me {text}, please"
    ((when, _, start, end, matched),) = pdt.Calendar().nlp(sentence, SOURCE)

    assert (when, matched.strip()) == (expected, text)
    assert sentence[start:end] == matched


def test_oclock_range():
    start, end, matched = pdt.Calendar().evalRanges(
        "5 o'clock pm - 7 o'clock pm", SOURCE.timetuple()
    )

    assert matched
    assert (start[3:5], end[3:5]) == ((17, 0), (19, 0))


@pytest.mark.parametrize("text", ["13 o'clock", "the o'clock news", "0 o'clock"])
def test_not_an_hour(text):
    result, context = pdt.Calendar().parseDT(text, SOURCE)

    assert result == SOURCE
    assert not context.hasDateOrTime
