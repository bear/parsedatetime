# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
The date separator of an ICU short date format is taken from a formatted date,
so a format that starts with the year must not lose its separator (#618)
"""

import pytest

from parsedatetime.pdt_locales.icu import date_separator


@pytest.mark.parametrize(
    "formatted, expected",
    [
        ("2003-10-30", "-"),  # y-MM-dd, sv_SE
        ("2003/10/30", "/"),  # y/MM/dd, ja_JP
        ("2003.10.30", "."),  # y.MM.dd, lt_LT
        ("2003. 10. 30.", "."),  # y. MM. dd., hu_HU
        ("10/30/2003", "/"),  # M/d/y, en_US
        ("30.10.2003", "."),  # d.MM.y, de_DE
        ("30/10/03", "/"),  # d/M/yy
    ],
)
def test_date_separator(formatted, expected):
    assert date_separator(formatted) == expected


def test_date_separator_falls_back_when_nothing_is_left():
    assert date_separator("2003") == "/"


def test_get_icu_keeps_the_separator_of_a_year_first_format():
    """The whole path through get_icu(), for the locales of #618."""
    pytest.importorskip("icu")

    from parsedatetime.pdt_locales.icu import get_icu

    assert get_icu("sv_SE").dateSep == ["-"]
