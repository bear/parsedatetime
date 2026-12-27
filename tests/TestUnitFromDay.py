# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test a unit without a number before "from" and a day, such as "week from tuesday"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 15)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("week from tuesday", datetime(2026, 12, 29, 9)),
        ("day from monday", datetime(2026, 12, 22, 9)),
        ("week from today", datetime(2026, 12, 30, 9)),
        ("month from today", datetime(2027, 1, 23, 9)),
        ("year from tomorrow", datetime(2027, 12, 24, 9)),
        ("a week from tuesday", datetime(2026, 12, 29, 9)),
    ],
)
def test_parse_and_nlp(text, expected):
    cal = pdt.Calendar()

    assert cal.parseDT(text, SOURCE)[0] == expected
    assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(expected, text)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("last week from monday", datetime(2026, 12, 14, 9)),
        ("this week from tuesday", datetime(2026, 12, 22, 9)),
        ("the week from monday to friday", datetime(2026, 12, 21, 9)),
    ],
)
def test_other_phrases_with_from(text, expected):
    assert pdt.Calendar().parseDT(text, SOURCE)[0] == expected
