# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test the Portuguese number words, whose compounds are read by rule
"""

from datetime import datetime, timedelta

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 15)

UP_TO_NINETEEN = """
zero um dois três quatro cinco seis sete oito nove
dez onze doze treze catorze quinze dezesseis dezessete dezoito dezenove
""".split()
TENS = "vinte trinta quarenta cinquenta sessenta setenta oitenta noventa".split()

# 0 to 99, as ICU spells them
SPELLINGS = UP_TO_NINETEEN + [
    f"{ten} e {unit}" if unit != "zero" else ten
    for ten in TENS
    for unit in UP_TO_NINETEEN[:10]
]


@pytest.fixture(scope="module")
def cal():
    return pdt.Calendar(pdt.Constants("pt_BR", usePyICU=False))


def test_every_number_is_read_whole(cal):
    assert len(SPELLINGS) == len(set(SPELLINGS)) == 100
    for value, words in enumerate(SPELLINGS):
        assert cal.ptc._numberValue(words) == value, words
        days = timedelta(days=value)
        for text, expected in (
            (f"há {words} dias", SOURCE - days),
            (f"{words} dias atrás", SOURCE - days),
            (f"{words} dias", SOURCE + days),
        ):
            assert cal.parseDT(text, SOURCE)[0] == expected, text
            assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(expected, text)]


@pytest.mark.parametrize(
    ("words", "value"),
    [
        ("uma", 1),
        ("duas", 2),
        ("tres", 3),
        ("quatorze", 14),
        ("vinte e uma", 21),
        ("trinta e duas", 32),
        ("vinte cinco", 25),
        ("cem", 100),
        ("cento e um", 101),
        ("cento e dez", 110),
        ("cento e trinta", 130),
        ("cento e noventa e nove", 199),
        ("duzentos", 200),
        ("duzentas e duas", 202),
        ("trezentos e sessenta e cinco", 365),
        ("quatrocentas e quarenta e quatro", 444),
        ("quinhentos e quinze", 515),
        ("seiscentos e seis", 606),
        ("setecentas e setenta", 770),
        ("oitocentos e oitenta e oito", 888),
        ("novecentos e noventa e nove", 999),
    ],
)
def test_other_spellings_and_hundreds(cal, words, value):
    text = f"{words} dias"

    assert cal.ptc._numberValue(words) == value
    assert cal.parseDT(text, SOURCE)[0] == SOURCE + timedelta(days=value)
    assert [m[4] for m in cal.nlp(text, SOURCE)] == [text]


@pytest.mark.parametrize(
    "words",
    [
        "",
        "vinte e",
        "vinte e dez",
        "vinte e zero",
        "vinte e trinta",
        "vinte e quatrocentos",
        "cento e",
        "cento e cem",
        "dezena",
        "a",
    ],
)
def test_not_a_number(cal, words):
    assert cal.ptc._numberValue(words) is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("daqui a duas semanas", datetime(2027, 1, 6, 10, 15)),
        ("Em Trinta E Cinco Minutos", datetime(2026, 12, 23, 10, 50)),
        ("há um ano", datetime(2025, 12, 23, 10, 15)),
        ("há cinco meses", datetime(2026, 7, 23, 10, 15)),
        ("há dois dias e três horas", datetime(2026, 12, 21, 7, 15)),
        ("três dias depois de amanhã", datetime(2026, 12, 28, 9)),
        # "dez" is also short for "dezembro"
        ("em dez dias", datetime(2027, 1, 2, 10, 15)),
        ("em dez  minutos", datetime(2026, 12, 23, 10, 25)),
        ("dez anos atrás", datetime(2016, 12, 23, 10, 15)),
    ],
)
def test_phrases(cal, text, expected):
    assert cal.parseDT(text, SOURCE)[0] == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("dez", datetime(2027, 12, 1, 10, 15)),
        ("10 dez", datetime(2027, 12, 10, 10, 15)),
        ("5 de dez de 2027", datetime(2027, 12, 5, 10, 15)),
        ("5-dez-2027", datetime(2027, 12, 5, 10, 15)),
        ("dez. 2027", datetime(2027, 12, 1, 10, 15)),
        ("10 dez 15:30", datetime(2027, 12, 10, 15, 30)),
        ("seg, 10 dez", datetime(2027, 12, 10, 10, 15)),
    ],
)
def test_short_december(cal, text, expected):
    assert cal.parseDT(text, SOURCE)[0] == expected
    assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(expected, text)]


@pytest.mark.parametrize("text", ["10 dez seg", "10 de dez seg"])
def test_december_before_a_weekday(cal, text):
    # "seg" is short for "segunda-feira" and for "segundo"
    assert cal.parseDT(text, SOURCE)[0] == datetime(2027, 12, 10, 10, 15)


def test_december_after_a_number_of_days(cal):
    matches = cal.nlp("Volto em dez dias ou em 5 dez", SOURCE)

    assert [(m[0], m[4].strip()) for m in matches] == [
        (datetime(2027, 1, 2, 10, 15), "dez dias"),
        (datetime(2027, 12, 5, 10, 15), "5 dez"),
    ]


@pytest.mark.parametrize(
    "text",
    ["cinco", "uma vez", "cada um", "dezenas de dias", "vinte e poucos dias"],
)
def test_not_read(cal, text):
    assert not cal.parseDT(text, SOURCE)[1].hasDateOrTime
    assert cal.nlp(text, SOURCE) is None


@pytest.mark.parametrize("text", ["durante a semana", "a hora", "a D. Maria"])
def test_article_is_not_a_number(cal, text):
    # "a" is "the" in Portuguese, not the English "a"
    assert cal.nlp(text, SOURCE) is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("duas horas e meia", datetime(2026, 12, 23, 12, 45)),
        ("há duas horas e meia", datetime(2026, 12, 23, 7, 45)),
        ("2 horas e meia atrás", datetime(2026, 12, 23, 7, 45)),
        ("um dia e meio", datetime(2026, 12, 24, 22, 15)),
        # typed without the accents
        ("ha cinco dias", datetime(2026, 12, 18, 10, 15)),
        ("cinco dias atras", datetime(2026, 12, 18, 10, 15)),
        ("ha 1 hora e 30 minutos", datetime(2026, 12, 23, 8, 45)),
        ("1 hora e 30 minutos atras", datetime(2026, 12, 23, 8, 45)),
        ("um mes atrás", datetime(2026, 11, 23, 10, 15)),
    ],
)
def test_halves_and_missing_accents(cal, text, expected):
    assert cal.parseDT(text, SOURCE)[0] == expected
    assert [(m[0], m[4]) for m in cal.nlp(text, SOURCE)] == [(expected, text)]


@pytest.mark.parametrize("text", ["5 ha", "ha muito tempo"])
def test_ha_without_a_duration(cal, text):
    assert cal.nlp(text, SOURCE) is None
