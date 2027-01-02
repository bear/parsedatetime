# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Dutch times of day with "'s", such as "'s morgens" and "'s avonds"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 30)


@pytest.fixture(scope="module")
def cal():
    return pdt.Calendar(pdt.Constants("nl_NL", usePyICU=False))


@pytest.mark.parametrize(
    "text, hour",
    [
        ("'s morgens", 6),
        ("'s middags", 12),
        ("'s avonds", 18),
        ("'s nachts", 21),
    ],
)
def test_time_of_day(cal, text, hour):
    for apostrophe in ("'", "\N{RIGHT SINGLE QUOTATION MARK}"):
        phrase = text.replace("'", apostrophe)
        result, context = cal.parseDT(phrase, SOURCE)
        assert result == datetime(2026, 12, 23, hour)
        assert context.hasTime and not context.hasDate

        (match,) = cal.nlp(f"Bel me {phrase}", SOURCE)
        assert match[0] == result

        # next to a day
        assert cal.parseDT(f"maandag {phrase}", SOURCE)[0] == datetime(
            2026, 12, 28, hour
        )
        # a clock time after it wins
        assert cal.parseDT(f"{phrase} 8:15", SOURCE)[0] == datetime(2026, 12, 23, 8, 15)
