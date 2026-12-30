# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 20)  # a Wednesday


@pytest.fixture(params=["en_US", "en_AU", "en_GB"])
def cal(request):
    return pdt.Calendar(pdt.Constants(request.param, usePyICU=False))


@pytest.mark.parametrize(
    "short, weekday",
    [
        ("weds", "wednesday"),
        ("Weds", "wednesday"),
        ("thur", "thursday"),
        ("thurs", "thursday"),
        ("THURS", "thursday"),
    ],
)
@pytest.mark.parametrize(
    "phrase",
    [
        "{}",
        "next {}",
        "last {}",
        "{} at 5pm",
        "5pm on {}",
        "{} next week",
        "eod {}",
    ],
)
def test_short_weekday_matches_full_name(cal, phrase, short, weekday):
    result = cal.parse(phrase.format(short), SOURCE)

    assert result == cal.parse(phrase.format(weekday), SOURCE)
    assert result[1].hasDate


@pytest.mark.parametrize("text", ["wedster", "thursby", "athurs"])
def test_weekday_word_boundaries(cal, text):
    assert cal.nlp(text, SOURCE) is None
