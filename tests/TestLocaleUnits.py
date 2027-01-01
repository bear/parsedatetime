# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test that every built-in locale defines all the units and so does not raise
on phrases with a modifier, such as "2 days ago" and "next month"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt
from parsedatetime import pdt_locales

SOURCE = datetime(2026, 12, 24, 10)

PHRASES = [
    "2 days ago",
    "3 weeks ago",
    "2 hours from now",
    "next month",
    "last week",
    "next year",
    "end of month",
    "end of day",
    "last day",
]


@pytest.mark.parametrize("locale", pdt_locales.locales)
def test_every_locale_defines_all_units(locale):
    ptc = pdt.Constants(locale, usePyICU=False)

    assert set(ptc.locale.units) == {
        "seconds",
        "minutes",
        "hours",
        "days",
        "weeks",
        "months",
        "years",
    }


@pytest.mark.parametrize("locale", pdt_locales.locales)
def test_every_short_unit_is_a_unit(locale):
    ptc = pdt.Constants(locale, usePyICU=False)
    units = {name for names in ptc.locale.units.values() for name in names}

    assert set(ptc.locale.re_values["qunits"].split("|")) <= units


@pytest.mark.parametrize(
    "locale, text",
    [
        ("fr_FR", "ouvert de 10 a 12"),
        ("fr_FR", "J'en ai 3 a vendre"),
        ("pt_BR", "2 w"),
        ("pt_BR", "2 y"),
    ],
)
def test_number_before_a_single_letter(locale, text):
    calendar = pdt.Calendar(pdt.Constants(locale, usePyICU=False))

    result, context = calendar.parseDT(text, SOURCE)
    assert result == SOURCE
    assert not context.hasDateOrTime
    assert calendar.nlp(text, SOURCE) is None


@pytest.mark.parametrize("locale", pdt_locales.locales)
@pytest.mark.parametrize("phrase", PHRASES)
def test_modifier_phrases_do_not_raise(locale, phrase):
    calendar = pdt.Calendar(pdt.Constants(locale, usePyICU=False))

    calendar.parse(phrase, SOURCE.timetuple())
    calendar.nlp(phrase, SOURCE)


@pytest.mark.parametrize(
    "locale, text, source, expected",
    [
        ("nl_NL", "over 3 weken", SOURCE, datetime(2027, 1, 14, 9)),
        ("nl_NL", "over 2 maanden", SOURCE, datetime(2027, 2, 24, 9)),
        # the last day of a month leads to the last day of the other month
        ("nl_NL", "over 1 maand", datetime(2026, 12, 31), datetime(2027, 1, 31, 9)),
        ("nl_NL", "over 2 maanden", datetime(2026, 12, 31), datetime(2027, 2, 28, 9)),
        ("nl_NL", "over maand", datetime(2026, 11, 30), datetime(2026, 12, 31, 9)),
        ("nl_NL", "over jaar", datetime(2028, 2, 29), datetime(2029, 2, 28)),
        ("de_DE", "in a monat", datetime(2026, 12, 31), datetime(2027, 1, 31, 9)),
    ],
)
def test_modifier_that_means_in(locale, text, source, expected):
    calendar = pdt.Calendar(pdt.Constants(locale, usePyICU=False))

    result, _ = calendar.parseDT(text, source)
    assert result == expected


@pytest.mark.parametrize(
    "locale, text, expected",
    [
        ("nl_NL", "1 seconde geleden", datetime(2026, 12, 24, 9, 59, 59)),
        ("nl_NL", "1 minuut geleden", datetime(2026, 12, 24, 9, 59)),
        ("nl_NL", "1 week geleden", datetime(2026, 12, 17, 10)),
        ("nl_NL", "volgende week", datetime(2026, 12, 31, 9)),
        ("nl_NL", "volgend jaar", datetime(2027, 1, 1, 9)),
        ("nl_NL", "25 december volgend jaar", datetime(2027, 12, 25, 9)),
        ("pt_BR", "30 segundos", datetime(2026, 12, 24, 10, 0, 30)),
        ("pt_BR", "há 5 minutos", datetime(2026, 12, 24, 9, 55)),
        ("ru_RU", "1 секунду назад", datetime(2026, 12, 24, 9, 59, 59)),
        ("ru_RU", "1 минуту назад", datetime(2026, 12, 24, 9, 59)),
        ("ru_RU", "2 дня назад", datetime(2026, 12, 22, 10)),
        ("ru_RU", "1 неделю назад", datetime(2026, 12, 17, 10)),
        ("ru_RU", "5 недель назад", datetime(2026, 11, 19, 10)),
        ("ru_RU", "5 месяцев назад", datetime(2026, 7, 24, 10)),
        ("ru_RU", "5 лет назад", datetime(2021, 12, 24, 10)),
    ],
)
def test_unit_forms_used_with_numbers(locale, text, expected):
    calendar = pdt.Calendar(pdt.Constants(locale, usePyICU=False))

    result, _ = calendar.parseDT(text, SOURCE)
    assert result == expected
    (match,) = calendar.nlp(text, SOURCE)
    assert (match[0], match[4]) == (expected, text)


def test_pt_br_units():
    calendar = pdt.Calendar(pdt.Constants("pt_BR", usePyICU=False))

    result, _ = calendar.parseDT("2 horas", SOURCE)
    assert result == datetime(2026, 12, 24, 12)

    result, _ = calendar.parseDT("3 semanas", SOURCE)
    assert result == datetime(2027, 1, 14, 10)

    result, _ = calendar.parseDT("1 ano", SOURCE)
    assert result == datetime(2027, 12, 24, 10)


def test_es_units():
    calendar = pdt.Calendar(pdt.Constants("es", usePyICU=False))

    result, _ = calendar.parseDT("5 minutos", SOURCE)
    assert result == datetime(2026, 12, 24, 10, 5)

    result, _ = calendar.parseDT("2 horas", SOURCE)
    assert result == datetime(2026, 12, 24, 12)

    result, _ = calendar.parseDT("3 días", SOURCE)
    assert result == datetime(2026, 12, 27, 10)

    result, _ = calendar.parseDT("2 semanas", SOURCE)
    assert result == datetime(2027, 1, 7, 10)

    result, _ = calendar.parseDT("1 año", SOURCE)
    assert result == datetime(2027, 12, 24, 10)
