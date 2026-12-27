# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test a day written after a comma, as in "Closed, 12 Feb 2051"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Closed, 12 Feb 2051", datetime(2051, 2, 12, 14, 30, 15)),
        ("Closed, 12 Feb", datetime(2027, 2, 12, 14, 30, 15)),
        ("8 am, 12 Feb 2051", datetime(2051, 2, 12, 8)),
        # after a month, a comma still comes before the year
        ("Jun 5, 10", datetime(2010, 6, 5, 14, 30, 15)),
        ("June, 2010", datetime(2010, 6, 1, 14, 30, 15)),
    ],
)
def test_comma_before_day(text, expected):
    result, context = pdt.Calendar().parseDT(text, SOURCE)

    assert result == expected
    assert context.hasDate
