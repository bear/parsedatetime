# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test the short month names of the Dutch locale, such as "mrt" for "maart"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 15)


def calendar():
    return pdt.Calendar(pdt.Constants("nl_NL", usePyICU=False))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("5 mrt 2027", datetime(2027, 3, 5, 10, 15)),
        ("5 mrt. 2027", datetime(2027, 3, 5, 10, 15)),
        ("5-mrt-2027", datetime(2027, 3, 5, 10, 15)),
        ("mrt 2027", datetime(2027, 3, 1, 10, 15)),
        ("5 mrt", datetime(2027, 3, 5, 10, 15)),
        ("5 mar 2027", datetime(2027, 3, 5, 10, 15)),
    ],
)
def test_short_month_names(text, expected):
    cal = calendar()

    assert cal.parseDT(text, SOURCE)[0] == expected
    assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(expected, text)]
