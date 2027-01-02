# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test "past" between a duration and a date or time, as in "5 minutes past noon"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2027, 1, 1, 9, 30)  # a Friday


def calendar(locale="en_US"):
    return pdt.Calendar(pdt.Constants(locale, usePyICU=False))


@pytest.mark.parametrize("locale", ["en_US", "en_GB", "en_AU"])
@pytest.mark.parametrize(
    "phrase, expected",
    [
        ("5 minutes past noon", datetime(2027, 1, 1, 12, 5)),
        ("2 hours past midnight", datetime(2027, 1, 1, 2)),
        ("10 minutes past 5pm", datetime(2027, 1, 1, 17, 10)),
        ("10 minutes past 5 p.m.", datetime(2027, 1, 1, 17, 10)),
        ("10 min past 17:00", datetime(2027, 1, 1, 17, 10)),
        ("5 minutes past noon tomorrow", datetime(2027, 1, 2, 12, 5)),
        ("an hour past noon", datetime(2027, 1, 1, 13)),
        ("half an hour past noon", datetime(2027, 1, 1, 12, 30)),
        ("an hour and a half past noon", datetime(2027, 1, 1, 13, 30)),
        ("1h30m past noon", datetime(2027, 1, 1, 13, 30)),
        ("2 days past tomorrow", datetime(2027, 1, 4, 9)),
        ("2 weeks past jan 15", datetime(2027, 1, 29, 9, 30)),
        ("2 weeks past january 15th", datetime(2027, 1, 29, 9, 30)),
        ("2 days past next friday", datetime(2027, 1, 10, 9)),
    ],
)
def test_duration_past_a_time_is_after_it(locale, phrase, expected):
    cal = calendar(locale)
    text = f"Call me {phrase}, please"
    (match,) = cal.nlp(text, SOURCE)

    assert cal.parseDT(phrase, SOURCE)[0] == expected
    assert match[0] == expected
    assert (match[4], text[match[2] : match[3]]) == (phrase, phrase)


@pytest.mark.parametrize(
    "unit",
    [word for words in pdt.Constants("en_US", False).units.values() for word in words],
)
@pytest.mark.parametrize("time", ["noon", "5pm", "friday", "today", "march 3"])
def test_past_is_the_same_as_after(unit, time):
    cal = calendar()
    past, context = cal.parseDT(f"2 {unit} past {time}", SOURCE)
    after, expected = cal.parseDT(f"2 {unit} after {time}", SOURCE)

    assert (past, context.accuracy) == (after, expected.accuracy)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("past noon", [(datetime(2027, 1, 1, 12), "noon")]),
        ("it's past midnight", [(datetime(2027, 1, 1), "midnight")]),
        ("half past 5pm", [(datetime(2027, 1, 1, 17), "5pm")]),
        ("past 5 minutes", [(datetime(2027, 1, 1, 9, 25), "past 5 minutes")]),
        ("an hour past due", [(datetime(2027, 1, 1, 10, 30), "an hour")]),
        ("10 minutes past the hour", [(datetime(2027, 1, 1, 9, 40), "10 minutes")]),
    ],
)
def test_other_uses_of_past_are_unchanged(text, expected):
    matches = calendar().nlp(text, SOURCE)

    assert [(match[0], match[4]) for match in matches] == expected
