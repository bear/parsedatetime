# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test a duration before or after a weekday with a time, as in "2 hours before
friday 5pm"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

# a Wednesday
SOURCE = datetime(2026, 12, 30, 10, 20, 30)


def calendar(locale="en_US"):
    return pdt.Calendar(pdt.Constants(locale, usePyICU=False))


@pytest.mark.parametrize(
    "locale, phrase, expected",
    [
        ("en_US", "2 hours before friday 5pm", datetime(2027, 1, 1, 15)),
        ("en_US", "2 hours after friday at 5pm", datetime(2027, 1, 1, 19)),
        ("en_US", "30 minutes before friday 17:00", datetime(2027, 1, 1, 16, 30)),
        (
            "en_US",
            "1 hour and 30 minutes before fri noon",
            datetime(2027, 1, 1, 10, 30),
        ),
        ("en_US", "1 hour before friday 12am", datetime(2026, 12, 31, 23)),
        ("en_US", "20 hours after friday 5pm", datetime(2027, 1, 2, 13)),
        ("en_US", "2 days before friday 5pm", datetime(2026, 12, 30, 17)),
        ("de_DE", "2 stunden vor freitag 17:00", datetime(2027, 1, 1, 15)),
        ("nl_NL", "2 uur voor vrijdag 17:00", datetime(2027, 1, 1, 15)),
    ],
)
def test_duration_is_counted_from_the_time(locale, phrase, expected):
    result, context = calendar(locale).parseDT(phrase, SOURCE)

    assert result == expected
    assert context.hasDate and context.hasTime


@pytest.mark.parametrize(
    "phrase, expected",
    [
        ("2 hours before friday", datetime(2027, 1, 1, 7)),
        ("2 days before friday next week", datetime(2027, 1, 6, 9)),
        ("2 days before friday at 5pm on january 9", datetime(2027, 1, 9, 17)),
    ],
)
def test_without_a_time_or_with_another_date_is_unchanged(phrase, expected):
    assert calendar().parseDT(phrase, SOURCE)[0] == expected


def test_nlp_counts_from_the_time():
    text = "Remind me 2 hours before friday 5pm, please"
    (match,) = calendar().nlp(text, SOURCE)

    assert match[0] == datetime(2027, 1, 1, 15)
    assert match[4] == "2 hours before friday 5pm"
