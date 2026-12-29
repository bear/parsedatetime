# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


@pytest.mark.parametrize(
    "text",
    [
        "İstanbul tomorrow",
        "İZMİR at 5pm",
        "Meet in İstanbul on friday",
    ],
)
def test_match_is_cut_at_the_right_place(text):
    (match,) = pdt.Calendar().nlp(text, SOURCE)
    _, _, start, end, matched = match

    assert matched == text[start:end]
    assert matched in ("tomorrow", "at 5pm", "on friday")


@pytest.mark.parametrize(
    ("text", "matched", "expected"),
    [
        ("tomorrow, call -2 hours", "-2 hours", datetime(2026, 12, 23, 12, 30, 15)),
        ("see 5pm (-2h)", "-2h", datetime(2026, 12, 23, 12, 30, 15)),
        ("-3 days and -2 hours", "-2 hours", datetime(2026, 12, 23, 12, 30, 15)),
        ("noon, foo -30 minutes", "-30 minutes", datetime(2026, 12, 23, 14, 0, 15)),
        # a line break joins a time and an offset, with or without a minus
        ("12pm\nin 2 days", "12pm\nin 2 days", datetime(2026, 12, 25, 12)),
        ("12pm\nin -2 days", "12pm\nin -2 days", datetime(2026, 12, 21, 12)),
        # the hyphen between two durations is not a minus
        ("2 hours-3 hours", "3 hours", datetime(2026, 12, 23, 17, 30, 15)),
        ("-2 days-3 hours", "-2 days-3 hours", datetime(2026, 12, 21, 11, 30, 15)),
        # the minus of the first one does not belong to the second one
        ("x-3 days, 2 hours", "2 hours", datetime(2026, 12, 23, 16, 30, 15)),
    ],
)
def test_minus_of_a_later_match(text, matched, expected):
    when, _, start, end, last = pdt.Calendar().nlp(text, SOURCE)[-1]

    assert (last, when) == (matched, expected)
    assert text[start:end] == matched
