# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test that "earlier" after a duration counts back in time, as "ago" does
"""

from datetime import datetime

import pytest

from parsedatetime import Calendar

REFERENCE = datetime(2026, 12, 23, 12)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("5 minutes earlier", datetime(2026, 12, 23, 11, 55)),
        ("5m earlier", datetime(2026, 12, 23, 11, 55)),
        ("an hour earlier", datetime(2026, 12, 23, 11)),
        ("an hour and a half earlier", datetime(2026, 12, 23, 10, 30)),
        ("three days earlier", datetime(2026, 12, 20, 12)),
        ("2 weeks earlier", datetime(2026, 12, 9, 12)),
        ("a month earlier", datetime(2026, 11, 23, 12)),
        ("2 years earlier", datetime(2024, 12, 23, 12)),
        ("2 days earlier at 5pm", datetime(2026, 12, 21, 17)),
    ],
)
def test_earlier_goes_back(text, expected):
    cal = Calendar()
    assert cal.parseDT(text, REFERENCE)[0] == expected
    (match,) = cal.nlp(f"It was {text}.", REFERENCE)
    assert match[0] == expected
    assert match[4] == text


@pytest.mark.parametrize(
    "text, expected",
    [
        ("1 hour and 30 minutes earlier", datetime(2026, 12, 23, 10, 30)),
        ("2 hours earlier than 5pm", datetime(2026, 12, 23, 15)),
        ("2 days earlier than May 5", datetime(2027, 5, 3, 12)),
    ],
)
def test_earlier_applies_to_the_whole_text(text, expected):
    assert Calendar().parseDT(text, REFERENCE)[0] == expected


@pytest.mark.parametrize(
    "text, date",
    [
        ("earlier today", "today"),
        ("tomorrow or earlier", "tomorrow"),
        ("no earlier than 5pm", "5pm"),
    ],
)
def test_earlier_without_a_duration_is_ignored(text, date):
    cal = Calendar()
    assert cal.parseDT(text, REFERENCE) == cal.parseDT(date, REFERENCE)
    (match,) = cal.nlp(text, REFERENCE)
    assert match[4] == date
