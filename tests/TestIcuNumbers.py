# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Building an ICU locale does not change the number words of other locales (#515)
"""

import pytest

import parsedatetime as pdt
from parsedatetime.pdt_locales import base, get_icu

pytest.importorskip("icu")


def test_icu_locale_leaves_the_shared_number_words_alone():
    before = dict(base.numbers)
    locale = get_icu("fr_FR")
    assert "cinq" in locale.numbers
    assert base.numbers == before


def test_english_without_icu_has_no_foreign_number_words():
    pdt.Constants("fr_FR", usePyICU=True)
    numbers = pdt.Constants("en_US", usePyICU=False).locale.numbers
    assert "cinq" not in numbers


def test_icu_sv_se_date_separator():
    locale = get_icu("sv_SE")
    assert locale.dateSep == ["-"]
