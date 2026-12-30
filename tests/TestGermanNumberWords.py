# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test the German number words from "null" to "zwanzig" and the tens
"""

from datetime import datetime, timedelta

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 15)

UP_TO_TWENTY = """
null eine zwei drei vier fünf sechs sieben acht neun zehn
elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn zwanzig
""".split()
TENS = "dreißig vierzig fünfzig sechzig siebzig achtzig neunzig".split()
WORDS = [
    *enumerate(UP_TO_TWENTY),
    *zip(range(30, 100, 10), TENS, strict=True),
    (30, "dreissig"),
    *((1, word) for word in ("ein", "einen", "einem", "einer", "eins")),
]


@pytest.fixture(scope="module")
def cal():
    return pdt.Calendar(pdt.Constants("de_DE", usePyICU=False))


@pytest.mark.parametrize(("value", "word"), WORDS)
def test_every_word_is_read(cal, value, word):
    minutes = timedelta(minutes=value)

    for text, expected in (
        (f"in {word} Minuten", SOURCE + minutes),
        (f"vor {word} Minuten", SOURCE - minutes),
    ):
        assert cal.parseDT(text, SOURCE)[0] == expected
        assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(expected, text)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("in einer Woche", datetime(2026, 12, 30, 10, 15)),
        ("Vor Drei Monaten", datetime(2026, 9, 23, 10, 15)),
        ("zwei Tage vor Freitag", datetime(2026, 12, 23, 9)),
        ("letzte zwei Wochen", datetime(2026, 12, 9, 9)),
        # these counted forward
        ("letzten 5 Stunden", datetime(2026, 12, 23, 5, 15)),
        ("vergangenen fünf Stunden", datetime(2026, 12, 23, 5, 15)),
    ],
)
def test_phrases(cal, text, expected):
    assert cal.parseDT(text, SOURCE)[0] == expected
    assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(expected, text)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("vor zwei Stunden und dreißig Minuten", datetime(2026, 12, 23, 7, 45)),
        ("die letzten 5 Stunden und 10 Minuten", datetime(2026, 12, 23, 5, 5)),
        ("eine Woche vor dem 5. Mai", datetime(2027, 4, 28, 10, 15)),
        ("um acht Uhr", datetime(2026, 12, 23, 8)),
        ("um ein Uhr", datetime(2026, 12, 23, 1)),
        ("morgen um zwölf Uhr im Büro", datetime(2026, 12, 24, 12)),
        ("morgen um acht", datetime(2026, 12, 24, 8)),
        ("um Mitternacht", datetime(2026, 12, 23, 0)),
        # a length of time, as with digits
        ("um drei Stunden", datetime(2026, 12, 23, 13, 15)),
    ],
)
def test_parse(cal, text, expected):
    assert cal.parseDT(text, SOURCE)[0] == expected


@pytest.mark.parametrize(
    "text",
    [
        "acht",
        "ein Test",
        "kein Tag",
        "eine Tagung",
        "um fünfzig Uhr",
        "wir bitten um eine",
        # a compound is one word, so its last part is not read alone
        "in einundzwanzig Tagen",
    ],
)
def test_not_read(cal, text):
    context = cal.parseDT(text, SOURCE, version=pdt.VERSION_CONTEXT_STYLE)[1]

    assert not context.hasDateOrTime
    assert cal.nlp(text, SOURCE) is None
