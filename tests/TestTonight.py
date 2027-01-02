# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test "tonight" next to another named time, such as "midnight tonight"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 15)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("midnight tonight", datetime(2026, 12, 24)),
        ("tonight at midnight", datetime(2026, 12, 24)),
        ("tonight midnight", datetime(2026, 12, 24)),
        ("dinner tonight", datetime(2026, 12, 23, 19)),
        ("tonight at dinner", datetime(2026, 12, 23, 19)),
        ("lunch tonight", datetime(2026, 12, 23, 12)),
        ("noon tonight", datetime(2026, 12, 23, 12)),
        ("2 hours before midnight tonight", datetime(2026, 12, 23, 22)),
        ("tonight", datetime(2026, 12, 23, 21)),
        ("midnight", datetime(2026, 12, 23)),
        ("midnight tomorrow", datetime(2026, 12, 24)),
        ("8pm tonight", datetime(2026, 12, 23, 20)),
    ],
)
def test_parse_and_nlp(text, expected):
    cal = pdt.Calendar()

    assert cal.parseDT(text, SOURCE)[0] == expected
    assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(expected, text)]
