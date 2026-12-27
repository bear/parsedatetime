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


@pytest.mark.parametrize(
    "words, minutes",
    [
        ("a hundred", 100),
        ("one hundred", 100),
        ("one hundred twenty", 120),
        ("two hundred and five", 205),
        ("nine hundred and ninety-nine", 999),
        ("a thousand", 1000),
        ("twenty five hundred", 2500),
        ("three thousand, four hundred and fifty", 3450),
        ("twelve thousand twenty", 12020),
    ],
)
@pytest.mark.parametrize(
    "template, sign",
    [
        ("{} minutes", 1),
        ("in {} minutes", 1),
        ("{} minutes from now", 1),
        ("{} minutes ago", -1),
    ],
)
def test_hundreds_and_thousands(words, minutes, template, sign):
    reference = datetime(2026, 12, 23, 12)
    result, _ = Calendar().parseDT(template.format(words), sourceTime=reference)
    assert result == reference + sign * timedelta(minutes=minutes)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("one hundred twenty days ago", datetime(2026, 8, 25, 12)),
        ("a hundred days before december 23 2026", datetime(2026, 9, 14, 12)),
        ("two hours and one hundred minutes ago", datetime(2026, 12, 23, 8, 20)),
        ("five minutes and two hours ago", datetime(2026, 12, 23, 9, 55)),
        ("a billion seconds ago", datetime(1995, 4, 16, 10, 13, 20)),
    ],
)
def test_hundreds_in_phrases(text, expected):
    result, _ = Calendar().parseDT(text, sourceTime=datetime(2026, 12, 23, 12))
    assert result == expected


def test_nlp_matches_the_whole_number():
    text = "Renew it in one hundred twenty days, not later"
    matches = Calendar().nlp(text, sourceTime=datetime(2026, 12, 23, 12))
    assert [(match[0], match[4]) for match in matches] == [
        (datetime(2027, 4, 22, 12), "in one hundred twenty days")
    ]


@pytest.mark.parametrize("text", ["half a hundred days", "hundred", "one hundred"])
def test_not_a_duration(text):
    reference = datetime(2026, 12, 23, 12)
    result, context = Calendar().parseDT(text, sourceTime=reference)
    assert result == reference
    assert not context.hasDateOrTime
