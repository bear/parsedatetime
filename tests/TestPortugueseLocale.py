# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test the words for days and times of day in the pt_BR locale
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

# a Friday
SOURCE = datetime(2026, 12, 25, 10)


@pytest.fixture
def cal():
    return pdt.Calendar(pdt.Constants("pt_BR", usePyICU=False))


@pytest.mark.parametrize(
    "text, expected",
    [
        ("hoje", datetime(2026, 12, 25, 9)),
        ("Amanhã", datetime(2026, 12, 26, 9)),
        ("amanha", datetime(2026, 12, 26, 9)),
        ("depois de amanhã", datetime(2026, 12, 27, 9)),
        ("ontem", datetime(2026, 12, 24, 9)),
        ("terça-feira", datetime(2026, 12, 29, 10)),
        ("terca-feira", datetime(2026, 12, 29, 10)),
        ("sábado", datetime(2026, 12, 26, 10)),
        ("sabado", datetime(2026, 12, 26, 10)),
        ("anteontem", datetime(2026, 12, 23, 9)),
        ("antes de ontem", datetime(2026, 12, 23, 9)),
        ("meio-dia", datetime(2026, 12, 25, 12)),
        ("meia-noite", datetime(2026, 12, 25, 0)),
        ("esta noite", datetime(2026, 12, 25, 21)),
        ("amanhã de manhã", datetime(2026, 12, 26, 6)),
        ("hoje à tarde", datetime(2026, 12, 25, 13)),
        ("ontem à noite", datetime(2026, 12, 24, 21)),
        ("domingo à noite", datetime(2026, 12, 27, 21)),
        ("15:30 amanhã", datetime(2026, 12, 26, 15, 30)),
        # the English words still work
        ("tomorrow", datetime(2026, 12, 26, 9)),
    ],
)
def test_day_words(cal, text, expected):
    assert cal.parseDT(text, sourceTime=SOURCE)[0] == expected
    assert [(m[0], m[4]) for m in cal.nlp(text, sourceTime=SOURCE)] == [
        (expected, text)
    ]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("amanhã às 15:30", datetime(2026, 12, 26, 15, 30)),
        ("amanhã ao meio-dia", datetime(2026, 12, 26, 12)),
        ("amanhã ao meio dia", datetime(2026, 12, 26, 12)),
    ],
)
def test_day_word_before_a_time(cal, text, expected):
    assert cal.parseDT(text, sourceTime=SOURCE)[0] == expected


@pytest.mark.parametrize("text", ["agora", "agora mesmo"])
def test_now(cal, text):
    result, context = cal.parseDT(text, sourceTime=SOURCE)
    assert result == SOURCE
    assert context.accuracy == pdt.pdtContext.ACU_NOW


def test_nlp_finds_day_words_in_a_sentence(cal):
    matches = cal.nlp("Paguei ontem e volto amanhã à tarde", sourceTime=SOURCE)
    assert [(m[0], m[4]) for m in matches] == [
        (datetime(2026, 12, 24, 9), "ontem"),
        (datetime(2026, 12, 26, 13), "amanhã à tarde"),
    ]


@pytest.mark.parametrize(
    "text", ["cheguei tarde", "café da manhã", "trabalho meio dia"]
)
def test_words_that_are_not_a_time_of_day(cal, text):
    assert cal.nlp(text, sourceTime=SOURCE) is None
