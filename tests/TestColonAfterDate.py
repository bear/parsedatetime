# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

from parsedatetime import Calendar, Constants

REFERENCE = datetime(2026, 12, 23, 12)


def parse(text, locale="en_US"):
    calendar = Calendar(Constants(locale, usePyICU=False))
    result, _ = calendar.parseDT(text, sourceTime=REFERENCE)
    return result


@pytest.mark.parametrize(
    "text, expected",
    [
        ("May 27: 3pm", datetime(2027, 5, 27, 15)),
        ("May 27th: 14:30", datetime(2027, 5, 27, 14, 30)),
        ("May 27, 2019: 14:30", datetime(2019, 5, 27, 14, 30)),
        ("Jan 5: 15:00", datetime(2027, 1, 5, 15)),
        ("27 May: 14:30", datetime(2027, 5, 27, 14, 30)),
    ],
)
def test_colon_after_a_date_does_not_hide_the_day_or_year(text, expected):
    assert parse(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("May 27 14:30", datetime(2027, 5, 27, 14, 30)),
        ("May 12:30", datetime(2027, 5, 1, 12, 30)),
        ("May 12 pm", datetime(2027, 5, 1, 12)),
    ],
)
def test_a_number_that_starts_a_time_is_still_a_time(text, expected):
    assert parse(text) == expected


def test_colon_after_a_date_in_german():
    assert parse("Mai 27: 14:30", "de_DE") == datetime(2027, 5, 27, 14, 30)
    assert parse("Mai 12:30", "de_DE") == datetime(2027, 5, 1, 12, 30)


def test_h_after_a_number_is_still_a_time_in_french():
    assert parse("mars 5h30", "fr_FR") == datetime(2027, 3, 1, 5, 30)
    assert parse("27 mars: 14:30", "fr_FR") == datetime(2027, 3, 27, 14, 30)
