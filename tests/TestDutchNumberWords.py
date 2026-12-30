# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test the Dutch number words from "nul" to "twintig" and the tens
"""

from datetime import datetime, timedelta

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 15)

UP_TO_TWENTY = """
nul een twee drie vier vijf zes zeven acht negen tien
elf twaalf dertien veertien vijftien zestien zeventien achttien negentien twintig
""".split()
TENS = "dertig veertig vijftig zestig zeventig tachtig negentig".split()
WORDS = [
    *enumerate(UP_TO_TWENTY),
    *zip(range(30, 100, 10), TENS, strict=True),
    (1, "één"),
]


@pytest.fixture(scope="module")
def cal():
    return pdt.Calendar(pdt.Constants("nl_NL", usePyICU=False))


@pytest.mark.parametrize(("value", "word"), WORDS)
def test_every_word_is_read(cal, value, word):
    minutes = timedelta(minutes=value)

    for text, expected in (
        (f"over {word} minuten", SOURCE + minutes),
        (f"{word} minuten geleden", SOURCE - minutes),
    ):
        assert cal.parseDT(text, SOURCE)[0] == expected
        assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(expected, text)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("over een week", datetime(2026, 12, 30, 10, 15)),
        ("Over Drie Dagen", datetime(2026, 12, 26, 10, 15)),
        ("over twee maanden", datetime(2027, 2, 23, 10, 15)),
        ("een jaar geleden", datetime(2025, 12, 23, 10, 15)),
        ("laatste vijf uur", datetime(2026, 12, 23, 5, 15)),
        # the word was skipped here, and the rest was read on its own
        ("een week na 5 mei", datetime(2027, 5, 12, 10, 15)),
        ("drie dagen na morgen", datetime(2026, 12, 27, 9)),
        ("twee weken voor maandag", datetime(2026, 12, 7, 9)),
    ],
)
def test_phrases(cal, text, expected):
    assert cal.parseDT(text, SOURCE)[0] == expected
    assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(expected, text)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("om vijf uur", datetime(2026, 12, 23, 5)),
        ("om één uur", datetime(2026, 12, 23, 1)),
        ("om nul uur", datetime(2026, 12, 23, 0)),
        ("om twintig uur", datetime(2026, 12, 23, 20)),
        ("morgen om twaalf uur", datetime(2026, 12, 24, 12)),
        ("om negen uur in het kantoor", datetime(2026, 12, 23, 9)),
        # lengths of time, as with digits
        ("om twee uur 30min", datetime(2026, 12, 23, 12, 45)),
        ("om dertig uur", datetime(2026, 12, 24, 16, 15)),
        ("om de twee uur", datetime(2026, 12, 23, 12, 15)),
    ],
)
def test_clock_hours(cal, text, expected):
    assert cal.parseDT(text, SOURCE)[0] == expected


@pytest.mark.parametrize(
    "text",
    [
        "om het uur",
        "vijf",
        "een vijfde dag",
        "eenheid",
        "tientallen dagen",
        # a compound is one word, so its last part is not read alone
        "over eenentwintig dagen",
        "honderdtwintig dagen",
    ],
)
def test_not_read(cal, text):
    context = cal.parseDT(text, SOURCE, version=pdt.VERSION_CONTEXT_STYLE)[1]

    assert not context.hasDateOrTime
    assert cal.nlp(text, SOURCE) is None
