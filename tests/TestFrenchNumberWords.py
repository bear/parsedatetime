# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test the French number words, whose compounds are read by rule
"""

from datetime import datetime, timedelta

import pytest

import parsedatetime as pdt
from parsedatetime.pdt_locales import load_locale, locales

SOURCE = datetime(2026, 12, 23, 10, 15)

# 0 to 99, as ICU spells them
SPELLINGS = """
zéro un deux trois quatre cinq six sept huit neuf
dix onze douze treize quatorze quinze seize dix-sept dix-huit dix-neuf
vingt vingt-et-un vingt-deux vingt-trois vingt-quatre
vingt-cinq vingt-six vingt-sept vingt-huit vingt-neuf
trente trente-et-un trente-deux trente-trois trente-quatre
trente-cinq trente-six trente-sept trente-huit trente-neuf
quarante quarante-et-un quarante-deux quarante-trois quarante-quatre
quarante-cinq quarante-six quarante-sept quarante-huit quarante-neuf
cinquante cinquante-et-un cinquante-deux cinquante-trois cinquante-quatre
cinquante-cinq cinquante-six cinquante-sept cinquante-huit cinquante-neuf
soixante soixante-et-un soixante-deux soixante-trois soixante-quatre
soixante-cinq soixante-six soixante-sept soixante-huit soixante-neuf
soixante-dix soixante-et-onze soixante-douze soixante-treize soixante-quatorze
soixante-quinze soixante-seize soixante-dix-sept soixante-dix-huit
soixante-dix-neuf
quatre-vingts quatre-vingt-un quatre-vingt-deux quatre-vingt-trois
quatre-vingt-quatre quatre-vingt-cinq quatre-vingt-six quatre-vingt-sept
quatre-vingt-huit quatre-vingt-neuf
quatre-vingt-dix quatre-vingt-onze quatre-vingt-douze quatre-vingt-treize
quatre-vingt-quatorze quatre-vingt-quinze quatre-vingt-seize
quatre-vingt-dix-sept quatre-vingt-dix-huit quatre-vingt-dix-neuf
""".split()


@pytest.fixture(scope="module")
def cal():
    return pdt.Calendar(pdt.Constants("fr_FR", usePyICU=False))


def test_every_number_is_spelled_once():
    assert len(SPELLINGS) == len(set(SPELLINGS)) == 100


def test_values(cal):
    for value, word in enumerate(SPELLINGS):
        assert cal.ptc._numberValue(word) == value, word
        assert cal.ptc._numberValue(word.replace("-", " ")) == value, word


def test_every_number_is_read_whole(cal):
    for value, word in enumerate(SPELLINGS):
        expected = SOURCE + timedelta(days=value)
        for number in (word, word.replace("-", " ")):
            text = "dans %s jours" % number
            assert cal.parseDT(text, SOURCE)[0] == expected, text
            assert [m[4] for m in cal.nlp(text, SOURCE)] == [text]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("dans vingt et une minutes", datetime(2026, 12, 23, 10, 36)),
        ("dans quatre\nvingt-deux minutes", datetime(2026, 12, 23, 11, 37)),
        ("dans Quatre-Vingt-Dix minutes", datetime(2026, 12, 23, 11, 45)),
        ("il y a trente-cinq minutes", datetime(2026, 12, 23, 9, 40)),
        ("trente minutes avant midi", datetime(2026, 12, 23, 11, 30)),
        ("dans deux heures et trente minutes", datetime(2026, 12, 23, 12, 45)),
        ("deux cents minutes avant midi", datetime(2026, 12, 23, 8, 40)),
        ("trois cents minutes après midi", datetime(2026, 12, 23, 17, 0)),
        ("vingt trente minutes", datetime(2026, 12, 23, 10, 45)),
        ("vingt et demain", datetime(2026, 12, 24, 9, 0)),
    ],
)
def test_phrases(cal, text, expected):
    assert cal.parseDT(text, SOURCE)[0] == expected


@pytest.mark.parametrize(
    ("words", "value"),
    [
        ("cent", 100),
        ("cent un", 101),
        ("cent sept", 107),
        ("cent dix-sept", 117),
        ("cent vingt et un", 121),
        ("cent trente", 130),
        ("cent-trente-cinq", 135),
        ("cent soixante et onze", 171),
        ("cent quatre-vingts", 180),
        ("cent quatre vingt dix sept", 197),
        ("deux cents", 200),
        ("deux cent trente-deux", 232),
        ("quatre cent quatre-vingt-quatre", 484),
        ("neuf-cent-quatre-vingt-dix-neuf", 999),
    ],
)
def test_hundreds(cal, words, value):
    assert cal.ptc._numberValue(words) == value
    for text in ("dans %s jours" % words, "%s jours" % words):
        assert cal.parseDT(text, SOURCE)[0] == SOURCE + timedelta(days=value)
        assert [m[4] for m in cal.nlp(text, SOURCE)] == [text]


@pytest.mark.parametrize(
    ("words", "value"),
    [("vingt-un", 21), ("quatre-vingt-et-un", 81), ("quatre-vingts-trois", 83)],
)
def test_misspelled(cal, words, value):
    assert cal.ptc._numberValue(words) == value


@pytest.mark.parametrize(
    "words",
    [
        "",
        "cent cent",
        "cent ",
        "vingt cents",
        "vingts",
        "vingt trente",
        "vingt et deux",
        "dix-dix",
        "jour",
    ],
)
def test_not_a_number(cal, words):
    assert cal.ptc._numberValue(words) is None


def test_other_locales_have_no_rule():
    with_rule = [name for name in locales if load_locale(name).number_compounds]
    assert with_rule == ["pt_BR", "fr_FR"]
