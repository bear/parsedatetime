# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""Test the German short month names reported by the ICU drift check."""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 15)


def calendar():
    return pdt.Calendar(pdt.Constants("de_DE", usePyICU=False))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("5. Sept. 2027", datetime(2027, 9, 5, 10, 15)),
        ("5. SEPT 2027", datetime(2027, 9, 5, 10, 15)),
        ("5-Sept-2027", datetime(2027, 9, 5, 10, 15)),
        ("Sept 2027", datetime(2027, 9, 1, 10, 15)),
        ("5. Sept", datetime(2027, 9, 5, 10, 15)),
        ("5. Sep. 2027", datetime(2027, 9, 5, 10, 15)),
        ("5. September 2027", datetime(2027, 9, 5, 10, 15)),
        ("5. März 2027", datetime(2027, 3, 5, 10, 15)),
        ("5. Maerz 2027", datetime(2027, 3, 5, 10, 15)),
        ("5. Mär. 2027", datetime(2027, 3, 5, 10, 15)),
        ("5. Mrz. 2027", datetime(2027, 3, 5, 10, 15)),
        ("5. Juni 2027", datetime(2027, 6, 5, 10, 15)),
        ("5. Juli 2027", datetime(2027, 7, 5, 10, 15)),
    ],
)
def test_short_month_names(text, expected):
    cal = calendar()

    assert cal.parseDT(text, SOURCE)[0] == expected
    assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(expected, text)]


@pytest.mark.parametrize("text", ["Septett", "Septime", "Septum"])
def test_words_that_start_like_september(text):
    assert calendar().nlp(text, SOURCE) is None
