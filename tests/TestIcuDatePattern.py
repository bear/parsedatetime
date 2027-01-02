# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""Numeric dates in ICU locales with non-Latin digits (#623)."""

import datetime

import pytest

import parsedatetime as pdt

pytest.importorskip("icu")


@pytest.mark.parametrize(
    "locale, text",
    [
        ("ar_EG", "13/12/2020"),
        ("bn_BD", "13/12/2020"),
        ("fa_IR", "20/12/13"),
    ],
)
def test_icu_numeric_date(locale, text):
    cal = pdt.Calendar(pdt.Constants(locale, usePyICU=True))
    assert cal.ptc.locale.dateSep == ["/"]
    result, context = cal.parseDT(text)
    assert context.hasDate
    assert result.date() == datetime.date(2020, 12, 13)
