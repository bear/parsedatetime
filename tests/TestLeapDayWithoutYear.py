# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt


@pytest.mark.parametrize(
    "source, phrase, expected",
    [
        # The next February 29 is not always in the next year: from
        # December 2026 it is in 2028, not 2027.
        (datetime(2026, 12, 29, 12), "feb 29", datetime(2028, 2, 29, 12)),
        (datetime(2026, 12, 29, 12), "29 feb", datetime(2028, 2, 29, 12)),
        (datetime(2026, 12, 29, 12), "02/29", datetime(2028, 2, 29, 12)),
        # Just after a leap day, the next one is four years away.
        (datetime(2024, 3, 1, 12), "feb 29", datetime(2028, 2, 29, 12)),
        (datetime(2024, 3, 1, 12), "02/29", datetime(2028, 2, 29, 12)),
        # 2100 is not a leap year, so after 2096 the next leap day
        # is in 2104.
        (datetime(2096, 3, 1, 12), "feb 29", datetime(2104, 2, 29, 12)),
        # An explicitly given invalid year is still rejected.
        (datetime(2026, 12, 29, 12), "feb 29 2025", datetime(2026, 12, 29, 12)),
        (datetime(2026, 12, 29, 12), "02/29/2025", datetime(2026, 12, 29, 12)),
    ],
)
def test_leap_day_without_year(source, phrase, expected):
    cal = pdt.Calendar(constants=pdt.Constants(localeID="en_US"))
    result, _context = cal.parseDT(phrase, sourceTime=source)
    assert result == expected
