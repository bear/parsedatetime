# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
"ago" counts back in Dutch and Portuguese
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

# a Friday
SOURCE = datetime(2026, 12, 25, 10)


def calendar(locale):
    return pdt.Calendar(pdt.Constants(locale, usePyICU=False))


@pytest.mark.parametrize(
    "locale, text, expected",
    [
        ("nl_NL", "3 dagen geleden", datetime(2026, 12, 22, 10)),
        ("nl_NL", "2 uur geleden", datetime(2026, 12, 25, 8)),
        ("nl_NL", "1,5 uur geleden", datetime(2026, 12, 25, 8, 30)),
        ("nl_NL", "1 dag en 2 uur geleden", datetime(2026, 12, 24, 8)),
        ("pt_BR", "3 dias atrás", datetime(2026, 12, 22, 10)),
        ("pt_BR", "1 dia e 2 horas atrás", datetime(2026, 12, 24, 8)),
        ("pt_BR", "há 3 dias", datetime(2026, 12, 22, 10)),
        ("pt_BR", "há 1 dia e 2 horas", datetime(2026, 12, 24, 8)),
        ("pt_BR", "há 3 dias atrás", datetime(2026, 12, 22, 10)),
    ],
)
def test_ago(locale, text, expected):
    result, _ = calendar(locale).parseDT(text, sourceTime=SOURCE)
    assert result == expected


@pytest.mark.parametrize(
    "locale, text",
    [
        ("nl_NL", "3 dagen geleden"),
        ("pt_BR", "3 dias atrás"),
        ("pt_BR", "há 3 dias"),
    ],
)
def test_nlp_matches_the_whole_phrase(locale, text):
    matches = calendar(locale).nlp(text, sourceTime=SOURCE)
    assert [(match[0], match[4]) for match in matches] == [
        (datetime(2026, 12, 22, 10), text)
    ]


@pytest.mark.parametrize("text", ["há reunião", "há uma festa"])
def test_ha_without_a_duration_is_not_a_date(text):
    assert calendar("pt_BR").nlp(text, sourceTime=SOURCE) is None
