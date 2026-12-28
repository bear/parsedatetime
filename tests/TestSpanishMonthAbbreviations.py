# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test the short month names of the Spanish locale, such as "sept" for "septiembre"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 15)


def calendar():
    return pdt.Calendar(pdt.Constants("es", usePyICU=False))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("5 sept 2027", datetime(2027, 9, 5, 10, 15)),
        ("5 sept. 2027", datetime(2027, 9, 5, 10, 15)),
        ("5 SEPT 2027", datetime(2027, 9, 5, 10, 15)),
        ("5-sept-2027", datetime(2027, 9, 5, 10, 15)),
        ("5 de sept de 2027", datetime(2027, 9, 5, 10, 15)),
        ("5 de sept. de 2027", datetime(2027, 9, 5, 10, 15)),
        ("sept 2027", datetime(2027, 9, 1, 10, 15)),
        ("5 de sept", datetime(2027, 9, 5, 10, 15)),
        ("5 sep 2027", datetime(2027, 9, 5, 10, 15)),
    ],
)
def test_short_month_names(text, expected):
    cal = calendar()

    assert cal.parseDT(text, SOURCE)[0] == expected
    assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(expected, text)]


@pytest.mark.parametrize("text", ["séptimo", "septimo", "séptima", "septeto"])
def test_words_that_start_like_september(text):
    assert calendar().nlp(text, SOURCE) is None
