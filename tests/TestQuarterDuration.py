# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Durations such as "quarter of an hour" and "three quarters of an hour"
"""

from datetime import datetime

import pytest

from parsedatetime import Calendar

# a Friday
SOURCE = datetime(2026, 12, 25, 10)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("quarter of an hour", datetime(2026, 12, 25, 10, 15)),
        ("a quarter of an hour", datetime(2026, 12, 25, 10, 15)),
        ("in a quarter of an hour", datetime(2026, 12, 25, 10, 15)),
        ("quarter of an hour ago", datetime(2026, 12, 25, 9, 45)),
        ("three quarters of an hour", datetime(2026, 12, 25, 10, 45)),
        ("three quarters of an hour ago", datetime(2026, 12, 25, 9, 15)),
        ("quarter of a day", datetime(2026, 12, 25, 16)),
        ("three quarters of a day", datetime(2026, 12, 26, 4)),
        # the existing half forms keep working
        ("half an hour", datetime(2026, 12, 25, 10, 30)),
        ("half a day", datetime(2026, 12, 25, 22)),
    ],
)
def test_quarter_of_a_unit(text, expected):
    result, _ = Calendar().parseDT(text, sourceTime=SOURCE)
    assert result == expected
