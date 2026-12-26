# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


@pytest.mark.parametrize(
    "phrase, expected",
    [
        ("next year", datetime(2027, 1, 1, 9)),
        ("last year", datetime(2025, 1, 1, 9)),
        ("end of month", datetime(2026, 12, 31, 9)),
        ("this month", datetime(2026, 12, 31, 9)),
        ("end of year", datetime(2026, 12, 31, 14, 30, 15)),
        ("eom", datetime(2026, 12, 31, 9)),
        ("eoy", datetime(2026, 12, 31, 9)),
    ],
)
def test_weekday_and_day_of_year_match_the_date(phrase, expected):
    result, _ = pdt.Calendar().parse(phrase, SOURCE)

    assert result[:8] == expected.timetuple()[:8]
