# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

from parsedatetime import Calendar, Constants
from parsedatetime.context import pdtContext

SOURCE = datetime(2026, 4, 30, 10, 0, 0)


def run_nlp(locale, text):
    cal = Calendar(Constants(locale, usePyICU=False))
    return cal.nlp(text, SOURCE)


@pytest.mark.parametrize(
    "locale, text",
    [
        ("fr_FR", "J'ai 5 chats et 12 chiens"),
        ("fr_FR", "Rendez-vous 10 rue de Paris"),
        ("fr_FR", "5"),
        ("de_DE", "Wir treffen uns 5 am Bahnhof"),
        ("es", "Llegamos 3 a Madrid"),
        ("es", "De 10 a 12"),
        ("pt_BR", "Vamos 5 a praia"),
        ("nl_NL", "Ik heb 5 a 6 appels"),
        ("ru_RU", "У меня 5 a яблок"),
    ],
)
def test_non_meridian_locales_do_not_match_meridian_patterns(locale, text):
    assert run_nlp(locale, text) is None


def test_french_numbers_do_not_create_false_matches_or_corrupt_dates():
    text = "Acheter 2 billets pour demain à 14h30"
    matches = run_nlp("fr_FR", text)
    assert matches == (
        (datetime(2026, 5, 1, 9, 0), pdtContext(pdtContext.ACU_DAY), 23, 29, "demain"),
        (
            datetime(2026, 4, 30, 14, 30),
            pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN),
            32,
            37,
            "14h30",
        ),
    )
    for _, _, start, end, matched in matches:
        assert matched == text[start:end]

    adjacent = "Rendez-vous 5 demain"
    (match,) = run_nlp("fr_FR", adjacent)
    assert match == (
        datetime(2026, 5, 1, 9, 0),
        pdtContext(pdtContext.ACU_DAY),
        14,
        20,
        "demain",
    )


def test_german_preposition_am_not_swept_into_weekday():
    text = "5 am Montag"
    (match,) = run_nlp("de_DE", text)
    assert match == (
        datetime(2026, 5, 4, 10, 0),
        pdtContext(pdtContext.ACU_DAY),
        5,
        11,
        "Montag",
    )


@pytest.mark.parametrize(
    "locale, text, expected_span",
    [
        ("fr_FR", "Rendez-vous à 15h30", "15h30"),
        ("fr_FR", "Rendez-vous à 15:30", "15:30"),
        ("de_DE", "Treffen um 14:30", "14:30"),
        ("es", "Reunión a las 14:30", "14:30"),
        ("pt_BR", "Reunião às 14:30", "14:30"),
        ("nl_NL", "Afspraak om 14:30", "14:30"),
        ("ru_RU", "Встреча в 14:30", "14:30"),
    ],
)
def test_non_meridian_locales_still_match_24h_times(locale, text, expected_span):
    (match,) = run_nlp(locale, text)
    dt, ctx, start, end, matched = match
    assert matched == expected_span
    assert matched == text[start:end]
    assert ctx == pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN)
    assert (
        (dt.hour, dt.minute) == (15, 30)
        if locale == "fr_FR"
        else (dt.hour, dt.minute) == (14, 30)
    )


@pytest.mark.parametrize("locale", ["en_US", "en_GB", "en_AU"])
def test_meridian_locales_still_match_am_pm(locale):
    text = "Meet at 5pm tomorrow"
    (match,) = run_nlp(locale, text)
    assert match == (
        datetime(2026, 5, 1, 17, 0),
        pdtContext(pdtContext.ACU_DAY | pdtContext.ACU_HOUR),
        5,
        20,
        "at 5pm tomorrow",
    )


@pytest.mark.parametrize(
    "text, matched, expected",
    [
        ("Meet at 5 p.m.", "at 5 p.m.", datetime(2026, 4, 30, 17)),
        ("Meet at 5 p.m. tomorrow", "at 5 p.m. tomorrow", datetime(2026, 5, 1, 17)),
        (
            "Meet at 5:30 P.M. on Friday.",
            "at 5:30 P.M. on Friday",
            datetime(2026, 5, 1, 17, 30),
        ),
        ("Open at 9 a.m., call us", "at 9 a.m.", datetime(2026, 4, 30, 9)),
        ("Closed (11p.m.) today", "11p.m.", datetime(2026, 4, 30, 23)),
        ("5 p.m tomorrow", "5 p.m tomorrow", datetime(2026, 5, 1, 17)),
    ],
)
def test_dotted_meridian_is_part_of_the_match(text, matched, expected):
    match = run_nlp("en_US", text)[0]
    assert match[4] == matched == text[match[2] : match[3]]
    assert match[0] == expected
