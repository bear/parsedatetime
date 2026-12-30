# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
"ago" counts back in Dutch, French, Portuguese and Russian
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
        ("ru_RU", "2 часа 15 минут назад", datetime(2026, 12, 25, 7, 45)),
        ("ru_RU", "1 день и 2 часа назад", datetime(2026, 12, 24, 8)),
        ("ru_RU", "2 часа назад", datetime(2026, 12, 25, 8)),
        ("ru_RU", "две минуты назад", datetime(2026, 12, 25, 9, 58)),
        ("ru_RU", "одну минуту назад", datetime(2026, 12, 25, 9, 59)),
        ("ru_RU", "одна минута", datetime(2026, 12, 25, 10, 1)),
        ("ru_RU", "два часа и две минуты назад", datetime(2026, 12, 25, 7, 58)),
        ("ru_RU", "2 часа 15 минут", datetime(2026, 12, 25, 12, 15)),
        ("fr_FR", "il y a 2 heures", datetime(2026, 12, 25, 8)),
        ("fr_FR", "il y a une heure", datetime(2026, 12, 25, 9)),
        ("fr_FR", "il y a 1,5 heures", datetime(2026, 12, 25, 8, 30)),
        ("fr_FR", "il y a 1 jour et 2 heures", datetime(2026, 12, 24, 8)),
        ("fr_FR", "il y a une semaine", datetime(2026, 12, 18, 9)),
        ("fr_FR", "il y a deux jours", datetime(2026, 12, 23, 9)),
        ("fr_FR", "il y a 2 jours", datetime(2026, 12, 23, 9)),
        ("nl_NL", "laatste 5 uur", datetime(2026, 12, 25, 5)),
        ("nl_NL", "vorige 3dagen", datetime(2026, 12, 22, 9)),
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


def test_nlp_counts_russian_compound_duration_back():
    ((result, _, _, _, text),) = calendar("ru_RU").nlp(
        "звонил 2 часа 15 минут назад", sourceTime=SOURCE
    )
    assert (result, text) == (datetime(2026, 12, 25, 7, 45), "2 часа 15 минут назад")


def test_nlp_counts_french_ago_back():
    ((result, _, _, _, text),) = calendar("fr_FR").nlp(
        "vu il y a 2 heures au bureau", sourceTime=SOURCE
    )
    assert (result, text) == (datetime(2026, 12, 25, 8), "il y a 2 heures")


@pytest.mark.parametrize(
    "text, expected",
    [
        ("dans 2 heures", datetime(2026, 12, 25, 12)),
        ("il y a une réunion dans 2 heures", datetime(2026, 12, 25, 12)),
    ],
)
def test_french_durations_ahead_stay_ahead(text, expected):
    result, _ = calendar("fr_FR").parseDT(text, sourceTime=SOURCE)
    assert result == expected


@pytest.mark.parametrize(
    "locale, text",
    [
        ("de_DE", "vor 1 Stunde und 30 Minuten"),
        ("pt_BR", "há 1 hora e 30 minutos"),
    ],
)
def test_nlp_counts_the_whole_duration_back(locale, text):
    ((result, _, start, end, matched),) = calendar(locale).nlp(text, sourceTime=SOURCE)
    assert result == datetime(2026, 12, 25, 8, 30)
    assert (start, end, matched) == (0, len(text), text)


@pytest.mark.parametrize(
    "text",
    [
        "vor 1 Stunde und 2 Stunden",
        "vor 1 Stunde oder 30 Minuten",
        "1 Stunde und 30 Minuten",
    ],
)
def test_nlp_keeps_separate_durations(text):
    assert len(calendar("de_DE").nlp(text, sourceTime=SOURCE)) == 2
