# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

from parsedatetime import Calendar, Constants

SOURCE = datetime(2026, 12, 23, 12)


@pytest.mark.parametrize("locale", ["en_US", "en_AU", "en_GB"])
@pytest.mark.parametrize(
    "text, expected",
    [
        ("yesterday at 5", datetime(2026, 12, 22, 5)),
        ("yesterday at 17", datetime(2026, 12, 22, 17)),
        ("tomorrow at 8", datetime(2026, 12, 24, 8)),
        ("Monday at 3", datetime(2026, 12, 28, 3)),
        ("Jan 14 at 10", datetime(2027, 1, 14, 10)),
        ("at 0", datetime(2026, 12, 23)),
        ("at 5", datetime(2026, 12, 23, 5)),
        ("at 23", datetime(2026, 12, 23, 23)),
        ("at 5:30", datetime(2026, 12, 23, 5, 30)),
        ("at 5pm", datetime(2026, 12, 23, 17)),
        ("at 5 hours", datetime(2026, 12, 23, 17)),
    ],
)
def test_hour_after_at(locale, text, expected):
    cal = Calendar(Constants(locale, usePyICU=False))
    result, context = cal.parseDT(text, SOURCE)
    assert result == expected
    assert context.hasTime


def test_nlp_hour_after_at():
    text = "We met yesterday at 5!"
    ((when, _, start, end, matched),) = Calendar().nlp(text, SOURCE)
    assert when == datetime(2026, 12, 22, 5)
    assert text[start:end] == matched == "yesterday at 5"


@pytest.mark.parametrize("text", ["5", "at 24", "at 25", "at 5 percent", "flat 5"])
def test_not_an_hour(text):
    cal = Calendar()
    _, context = cal.parseDT(text, SOURCE)
    assert not context.hasDateOrTime
    assert cal.nlp(text, SOURCE) is None
