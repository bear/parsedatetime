# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test the short month names of the French locale, such as "janv" for "janvier"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 15)


def calendar():
    return pdt.Calendar(pdt.Constants("fr_FR", usePyICU=False))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("5 janv 2027", datetime(2027, 1, 5, 10, 15)),
        ("5 janv. 2027", datetime(2027, 1, 5, 10, 15)),
        ("5-janv-2027", datetime(2027, 1, 5, 10, 15)),
        ("janv 2027", datetime(2027, 1, 1, 10, 15)),
        ("5 févr. 2027", datetime(2027, 2, 5, 10, 15)),
        ("5 fevr 2027", datetime(2027, 2, 5, 10, 15)),
        ("5 juin 2027", datetime(2027, 6, 5, 10, 15)),
        ("5 juil 2027", datetime(2027, 7, 5, 10, 15)),
        ("5 juill 2027", datetime(2027, 7, 5, 10, 15)),
        ("5 juill. 2027", datetime(2027, 7, 5, 10, 15)),
        ("5-juill-2027", datetime(2027, 7, 5, 10, 15)),
        ("5 juillet 2027", datetime(2027, 7, 5, 10, 15)),
        ("5 août 2027", datetime(2027, 8, 5, 10, 15)),
        ("5 jan 2027", datetime(2027, 1, 5, 10, 15)),
        ("5 fév 2027", datetime(2027, 2, 5, 10, 15)),
        ("5 sep 2027", datetime(2027, 9, 5, 10, 15)),
    ],
)
def test_short_month_names(text, expected):
    cal = calendar()

    assert cal.parseDT(text, SOURCE)[0] == expected
    assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(expected, text)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("dans sept jours", datetime(2026, 12, 30, 10, 15)),
        ("dans sept minutes", datetime(2026, 12, 23, 10, 22)),
    ],
)
def test_sept_is_a_number(text, expected):
    cal = calendar()

    assert cal.parseDT(text, SOURCE)[0] == expected
    assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(expected, text)]
