# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


@pytest.mark.parametrize("locale", ["en_US", "en_AU", "en_GB"])
@pytest.mark.parametrize(
    "short, full",
    [
        ("2 hrs", "2 hours"),
        ("in 2hrs 5 mins", "in 2 hours 5 minutes"),
        ("3 wks ago", "3 weeks ago"),
        ("2 mths from tomorrow", "2 months from tomorrow"),
        ("2 yrs ago", "2 years ago"),
    ],
)
def test_short_plural_is_the_same_unit(locale, short, full):
    calendar = pdt.Calendar(pdt.Constants(locale, usePyICU=False))

    result, context = calendar.parseDT(short, SOURCE)

    assert result != SOURCE
    assert (result, context) == calendar.parseDT(full, SOURCE)


def test_nlp_matches_the_whole_unit():
    (match,) = pdt.Calendar().nlp("Call back in 2 hrs please", SOURCE)

    assert match[0] == datetime(2026, 12, 23, 16, 30, 15)
    assert match[4] == "in 2 hrs"
