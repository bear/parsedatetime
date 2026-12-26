# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt


@pytest.mark.parametrize(
    "phrase, expected",
    [
        ("tomorrow end of day", datetime(2025, 1, 1, 17)),
        ("end of day tomorrow", datetime(2025, 1, 1, 17)),
        ("yesterday end of day", datetime(2024, 12, 30, 17)),
        ("end of day next friday", datetime(2025, 1, 10, 17)),
        ("next friday end of day", datetime(2025, 1, 10, 17)),
        ("end of day last friday", datetime(2024, 12, 27, 17)),
        ("end of day next week", datetime(2025, 1, 7, 17)),
        ("end of day friday", datetime(2025, 1, 3, 17)),
        ("friday end of day", datetime(2025, 1, 3, 17)),
        ("end of day next hour", datetime(2024, 12, 31, 18)),
        ("end of day next friday at 3pm", datetime(2025, 1, 10, 15)),
    ],
)
def test_end_of_day_with_relative_day(phrase, expected):
    cal = pdt.Calendar(constants=pdt.Constants(localeID="en_US"))
    result, context = cal.parse(phrase, datetime(2024, 12, 31, 13, 35))

    assert result == expected.timetuple()
    assert context.hasDate and context.hasTime
