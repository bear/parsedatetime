# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Spanish and Portuguese dates written with "de", as in "5 de enero de 2027"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

# a Friday
SOURCE = datetime(2026, 12, 25, 10)


@pytest.mark.parametrize(
    "locale, text, expected",
    [
        ("es", "5 de enero de 2027", datetime(2027, 1, 5, 10)),
        ("es", "5 de enero del 2028", datetime(2028, 1, 5, 10)),
        ("es", "5 de enero", datetime(2027, 1, 5, 10)),
        ("es", "enero de 2028", datetime(2028, 1, 1, 10)),
        ("es", "lunes, 5 de enero de 2027", datetime(2027, 1, 5, 10)),
        ("pt_BR", "5 de março de 2027", datetime(2027, 3, 5, 10)),
        ("pt_BR", "5 de março de 2028", datetime(2028, 3, 5, 10)),
        ("pt_BR", "março de 2028", datetime(2028, 3, 1, 10)),
    ],
)
def test_date_written_with_de(locale, text, expected):
    cal = pdt.Calendar(pdt.Constants(locale, usePyICU=False))
    result, _ = cal.parseDT(text, sourceTime=SOURCE)
    assert result == expected
    matches = cal.nlp(text, sourceTime=SOURCE)
    assert [(match[0], match[4]) for match in matches] == [(expected, text)]
