# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test durations whose quantity is spelled out in words
"""

from datetime import datetime, timedelta

import pytest

from parsedatetime import Calendar


@pytest.mark.parametrize(
    "words, minutes",
    [
        ("twenty", 20),
        ("twenty five", 25),
        ("twenty-five", 25),
        ("thirty", 30),
        ("forty five", 45),
        ("ninety-nine", 99),
    ],
)
@pytest.mark.parametrize(
    "template, sign",
    [
        ("in {} minutes", 1),
        ("{} minutes from now", 1),
        ("{} minutes ago", -1),
    ],
)
def test_number_words_above_twenty(words, minutes, template, sign):
    reference = datetime(2026, 12, 23, 12)
    result, _ = Calendar().parseDT(template.format(words), sourceTime=reference)
    assert result == reference + sign * timedelta(minutes=minutes)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("in half an hour", datetime(2026, 12, 23, 12, 30)),
        ("half an hour from now", datetime(2026, 12, 23, 12, 30)),
        ("half an hour ago", datetime(2026, 12, 23, 11, 30)),
        ("in half a day", datetime(2026, 12, 24, 0)),
        ("in an hour", datetime(2026, 12, 23, 13)),
    ],
)
def test_half(text, expected):
    result, _ = Calendar().parseDT(text, sourceTime=datetime(2026, 12, 23, 12))
    assert result == expected
