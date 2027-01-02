# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test the short month names of the Russian locale, such as "сент" for "сентября"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 15)


def calendar():
    return pdt.Calendar(pdt.Constants("ru_RU", usePyICU=False))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("5 февр 2027", datetime(2027, 2, 5, 10, 15)),
        ("5 февр. 2027", datetime(2027, 2, 5, 10, 15)),
        ("5 мар 2027", datetime(2027, 3, 5, 10, 15)),
        ("5 мая 2027", datetime(2027, 5, 5, 10, 15)),
        ("5 сент 2027", datetime(2027, 9, 5, 10, 15)),
        ("5-сент-2027", datetime(2027, 9, 5, 10, 15)),
        ("5 нояб. 2027", datetime(2027, 11, 5, 10, 15)),
        ("нояб 2027", datetime(2027, 11, 1, 10, 15)),
        ("5 ноя 2027", datetime(2027, 11, 5, 10, 15)),
        ("5 ноя. 2027", datetime(2027, 11, 5, 10, 15)),
        ("5-ноя-2027", datetime(2027, 11, 5, 10, 15)),
        ("5 ноября 2027", datetime(2027, 11, 5, 10, 15)),
        ("5 фев 2027", datetime(2027, 2, 5, 10, 15)),
        ("5 мрт 2027", datetime(2027, 3, 5, 10, 15)),
        ("5 май 2027", datetime(2027, 5, 5, 10, 15)),
        ("5 сен 2027", datetime(2027, 9, 5, 10, 15)),
        ("5 нбр 2027", datetime(2027, 11, 5, 10, 15)),
    ],
)
def test_short_month_names(text, expected):
    cal = calendar()

    assert cal.parseDT(text, SOURCE)[0] == expected
    assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(expected, text)]
