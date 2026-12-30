# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

from parsedatetime import Calendar


@pytest.mark.parametrize(
    "text",
    [
        "Sun Mar  4 07:20:44 2018",  # ctime()
        "Sun  4 Mar 07:20:44 CET 2018",  # date
        "Sun Mar  4 07:20:44 AM CET 2018",
        "Mar 4 07:20:44 2018",
    ],
)
def test_year_after_the_time(text):
    result, context = Calendar().parseDT(text, sourceTime=datetime(2015, 11, 5, 12))
    assert result == datetime(2018, 3, 4, 7, 20, 44)
    assert context.hasDate and context.hasTime


def test_ctime_output_is_read_back():
    for month in range(1, 13):
        moment = datetime(1999, month, 28, 23, 59, 59)
        assert Calendar().parseDT(moment.ctime(), datetime(2015, 11, 5))[0] == moment


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Mar 4 07:20:44", datetime(2016, 3, 4, 7, 20, 44)),
        ("Mar 4 2018", datetime(2018, 3, 4, 12)),
        ("tomorrow 2018", datetime(2015, 11, 6, 20, 18)),
    ],
)
def test_other_text_is_unchanged(text, expected):
    assert Calendar().parseDT(text, sourceTime=datetime(2015, 11, 5, 12))[0] == expected
