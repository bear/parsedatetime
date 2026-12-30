# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("first of nov", datetime(2027, 11, 1, 14, 30, 15)),
        ("second of nov", datetime(2027, 11, 2, 14, 30, 15)),
        ("Third of March 2028", datetime(2028, 3, 3, 14, 30, 15)),
        ("the twelfth of january", datetime(2027, 1, 12, 14, 30, 15)),
        ("twentieth of may", datetime(2027, 5, 20, 14, 30, 15)),
        ("twenty-first of june", datetime(2027, 6, 21, 14, 30, 15)),
        ("thirty first of december", datetime(2026, 12, 31, 14, 30, 15)),
        ("second of november at 5pm", datetime(2027, 11, 2, 17)),
    ],
)
def test_spelled_out_day(text, expected):
    result, context = pdt.Calendar().parseDT(text, SOURCE)

    assert result == expected
    assert context.hasDate


def test_nlp_includes_the_day():
    (match,) = pdt.Calendar().nlp("Due second of november please", SOURCE)

    assert match[0] == datetime(2027, 11, 2, 14, 30, 15)
    assert match[4].strip() == "second of november"


def test_ordinal_without_a_month_is_not_a_day():
    assert pdt.Calendar().nlp("the second of three talks", SOURCE) is None
