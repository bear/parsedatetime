# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import date, datetime

import pytest

import parsedatetime as pdt


def test_last_night_with_trailing_text():
    calendar = pdt.Calendar(constants=pdt.Constants(localeID="en_US"))
    result, _ = calendar.parseDT(
        "last night at the concert", sourceTime=date(2016, 4, 13)
    )

    assert result == datetime(2016, 4, 12, 21, 0)


@pytest.mark.parametrize(
    "phrase, hour",
    [
        ("next night with bob", 21),
        ("next morning at the concert", 6),
    ],
)
def test_next_daypart_with_trailing_text(phrase, hour):
    calendar = pdt.Calendar(constants=pdt.Constants(localeID="en_US"))
    result, _ = calendar.parseDT(phrase, sourceTime=datetime(2026, 12, 23, 10))

    assert result == datetime(2026, 12, 24, hour)
