# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("first of nov", datetime(2027, 11, 1, 14, 30, 15)),
        ("second of nov", datetime(2027, 11, 2, 14, 30, 15)),
        ("Third of March 2028", datetime(2028, 3, 3, 14, 30, 15)),
        ("the twelfth of january", datetime(2027, 1, 12, 14, 30, 15)),
        ("twentieth of may", datetime(2027, 5, 20, 14, 30, 15)),
        ("twenty-first of june", datetime(2027, 6, 21, 14, 30, 15)),
        ("thirty first of december", datetime(2026, 12, 31, 14, 30, 15)),
        ("second of november at 5pm", datetime(2027, 11, 2, 17)),
    ],
)
def test_spelled_out_day(text, expected):
    result, context = pdt.Calendar().parseDT(text, SOURCE)

    assert result == expected
    assert context.hasDate


@pytest.mark.parametrize("separator", [" ", "  ", "\t", "\u00a0"])
@pytest.mark.parametrize("ordinal, day", [("first", 21), ("second", 22)])
def test_compound_ordinal_keeps_the_whole_day(separator, ordinal, day):
    cal = pdt.Calendar()
    text = f"twenty{separator}{ordinal} of March"
    expected = datetime(2027, 3, day, 14, 30, 15)

    assert cal.parseDT(text, SOURCE)[0] == expected
    (match,) = cal.nlp(f"Due {text} please", SOURCE)
    assert match[0] == expected
    assert match[4].strip() == text


def test_twenty_second_without_a_month_remains_a_duration():
    result, _ = pdt.Calendar().parseDT("twenty second", SOURCE)
    assert result == datetime(2026, 12, 23, 14, 30, 35)


def test_nlp_includes_the_day():
    (match,) = pdt.Calendar().nlp("Due second of november please", SOURCE)

    assert match[0] == datetime(2027, 11, 2, 14, 30, 15)
    assert match[4].strip() == "second of november"


def test_ordinal_without_a_month_is_not_a_day():
    assert pdt.Calendar().nlp("the second of three talks", SOURCE) is None


@pytest.mark.parametrize(
    "text, numeric",
    [
        ("thirteen october 2015", "13 october 2015"),
        ("October Thirteen 2015", "October 13 2015"),
        ("twenty-nine February 2024", "29 February 2024"),
        ("December thirty one 2015", "December 31 2015"),
        ("February twenty nine 2019", "February 29 2019"),
        ("April twenty  two 2024  ", "April 22 2024"),
    ],
)
def test_cardinal_day_with_year(text, numeric):
    cal = pdt.Calendar()
    expected, context = cal.parseDT(numeric, SOURCE)
    assert cal.parseDT(text, SOURCE) == (expected, context)
    (match,) = cal.nlp(text, SOURCE)
    assert match == (expected, context, 0, len(text.rstrip()), text.rstrip())


@pytest.mark.parametrize(
    "text, expected",
    [
        ("a November 2015", "November 2015"),
        ("thirty two October 2015", "October 2015"),
        ("thirteenish October 2015", "October 2015"),
        ("thirteen October", "October"),
        ("item thirteen October 2015", "October 2015"),
        ("thirteen. October 2015", "October 2015"),
    ],
)
def test_number_not_part_of_a_date(text, expected):
    cal = pdt.Calendar()
    assert cal.parseDT(text, SOURCE) == cal.parseDT(expected, SOURCE)
    (match,) = cal.nlp(text, SOURCE)
    assert match[4].strip(" .") == expected


@pytest.mark.parametrize("clock", ["0830", "０８３０"])
def test_leading_zero_clock_is_not_a_year(clock):
    result, context = pdt.Calendar().parseDT(f"October thirteen {clock}", SOURCE)
    assert context.hasTime
    assert (result.hour, result.minute) == (8, 30)


def test_cardinal_day_respects_parse_length():
    cal = pdt.Calendar()
    cal.max_parse_length = 16
    matches = cal.nlp("October thirteen 2015", SOURCE)
    assert [m[4] for m in matches] == ["October", "2015"]
