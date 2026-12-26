# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test a 12-hour time written before a date with a year, as in
"8:00 am Sun, 12 Feb 2051"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("8:00 am Sun, 12 Feb 2051", datetime(2051, 2, 12, 8)),
        ("8:00:17 AM on Mon, 12 Nov 1973", datetime(1973, 11, 12, 8, 0, 17)),
        ("5:59p Sun, 10 Jun 2001", datetime(2001, 6, 10, 17, 59)),
        ("8 am, 12 Feb 2051", datetime(2051, 2, 12, 8)),
        # an hour after the date is still not its year
        ("Feb 24th 12PM", datetime(2027, 2, 24, 12)),
    ],
)
def test_time_before_date(text, expected):
    result, context = pdt.Calendar().parseDT(text, SOURCE)

    assert result == expected
    assert context.hasDate and context.hasTime


def test_nlp_reads_the_day_after_a_time():
    (match,) = pdt.Calendar().nlp("Call at 8:00 am Sun, 12 Feb 2051", SOURCE)

    assert match[0] == datetime(2051, 2, 12, 8)
