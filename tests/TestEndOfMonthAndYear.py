# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 20, 30)


@pytest.mark.parametrize(
    "phrase, expected",
    [
        ("end of next month", datetime(2027, 1, 31, 9)),
        ("end of last month", datetime(2026, 11, 30, 9)),
        ("end of this month", datetime(2026, 12, 31, 9)),
        ("end of next month at 5pm", datetime(2027, 1, 31, 17)),
        ("5pm on the last day of next month", datetime(2027, 1, 31, 17)),
        ("end of march", datetime(2027, 3, 31, 10, 20, 30)),
        ("end of december", datetime(2026, 12, 31, 10, 20, 30)),
        ("end of Dec", datetime(2026, 12, 31, 10, 20, 30)),
        ("end of feb 2028", datetime(2028, 2, 29, 10, 20, 30)),
        ("end of next year", datetime(2027, 12, 31, 9)),
        ("end of last year", datetime(2025, 12, 31, 9)),
        ("end of march 5", datetime(2027, 3, 5, 10, 20, 30)),
    ],
)
def test_end_of_month_and_year(phrase, expected):
    result, context = pdt.Calendar().parseDT(phrase, SOURCE)

    assert result == expected
    assert context.hasDate


@pytest.mark.parametrize(
    "phrase, expected",
    [
        ("last day of next month", datetime(2027, 1, 31, 9)),
        ("last day of last month", datetime(2026, 11, 30, 9)),
        ("last day of previous month", datetime(2026, 11, 30, 9)),
        ("last day of this month", datetime(2026, 12, 31, 9)),
        ("last day of month", datetime(2026, 12, 31, 9)),
        ("last day of the month", datetime(2026, 12, 31, 9)),
        ("last day of the next month", datetime(2027, 1, 31, 9)),
        ("Last Day of Next Month", datetime(2027, 1, 31, 9)),
        ("last day of next month at 5pm", datetime(2027, 1, 31, 17)),
        ("last day of february", datetime(2027, 2, 28, 10, 20, 30)),
        ("the last day of feb 2028", datetime(2028, 2, 29, 10, 20, 30)),
        ("last day of next year", datetime(2027, 12, 31, 9)),
    ],
)
def test_last_day_of_month_and_year(phrase, expected):
    result, context = pdt.Calendar().parseDT(phrase, SOURCE)

    assert result == expected
    assert context.hasDate

    matches = pdt.Calendar().nlp(phrase, SOURCE)
    assert [match[0] for match in matches] == [expected]


def test_last_day_alone_is_still_the_day_before():
    result, _ = pdt.Calendar().parseDT("last day", SOURCE)

    assert result == datetime(2026, 12, 22, 9)


@pytest.mark.parametrize("locale", ["fr_FR", "nl_NL", "ru_RU"])
def test_last_day_of_in_a_locale_without_end_of(locale):
    calendar = pdt.Calendar(pdt.Constants(locale, usePyICU=False))

    result, _ = calendar.parseDT("last day of next month", SOURCE)

    assert result == SOURCE


@pytest.mark.parametrize(
    "phrase",
    [
        "last day of this month",
        "last day of next month",
        "last day of next year",
        "last day of february",
        "last day of feb 2028",
    ],
)
def test_last_day_of_is_accurate_to_the_day(phrase):
    _, context = pdt.Calendar().parseDT(phrase, SOURCE)

    assert context.accuracy & context.ACU_DAY


@pytest.mark.parametrize(
    "phrase, expected",
    [
        ("5pm on the end of next month", datetime(2027, 1, 31, 17)),
        ("5pm end of next month", datetime(2027, 1, 31, 17)),
        ("17:00 end of next month", datetime(2027, 1, 31, 17)),
        ("5 p.m. end of next month", datetime(2027, 1, 31, 17)),
        ("5 a.m. end of next month", datetime(2027, 1, 31, 5)),
        ("5 P.M. end of next month", datetime(2027, 1, 31, 17)),
        ("5pm on the end of last month", datetime(2026, 11, 30, 17)),
        ("5pm end of this month", datetime(2026, 12, 31, 17)),
        ("5pm on the end of next year", datetime(2027, 12, 31, 17)),
        ("9am end of next week", datetime(2027, 1, 1, 9)),
    ],
)
def test_time_before_end_of(phrase, expected):
    result, context = pdt.Calendar().parseDT(phrase, SOURCE)

    assert result == expected
    assert context.hasDate
    assert context.hasTime


@pytest.mark.parametrize(
    "phrase",
    [
        "3 days to the end of next month",
        "pay 100 dollars end of next month",
        "order 2030 end of next month",
        "2 a day end of next month",
    ],
)
def test_other_number_before_end_of(phrase):
    result, _ = pdt.Calendar().parseDT(phrase, SOURCE)

    assert result == datetime(2027, 1, 31, 9)


@pytest.mark.parametrize(
    "phrase, expected",
    [
        ("5pm on the last day of next month", datetime(2027, 1, 31, 17)),
        ("5pm on the end of next month", datetime(2027, 1, 31, 17)),
        ("5pm the last day of next month", datetime(2027, 1, 31, 17)),
        ("noon on the last day of next month", datetime(2027, 1, 31, 12)),
    ],
)
def test_nlp_keeps_the_time_with_the_end_of_a_period(phrase, expected):
    matches = pdt.Calendar().nlp(phrase, SOURCE)

    assert [(match[0], match[4]) for match in matches] == [(expected, phrase)]


@pytest.mark.parametrize(
    "phrase",
    [
        "friday 5pm on the last day of next month",
        "May 5 5pm the end of next month",
        "in 2 days 5pm on the end of next month",
    ],
)
def test_nlp_keeps_a_dated_time_apart_from_the_end_of_a_period(phrase):
    matches = pdt.Calendar().nlp(phrase, SOURCE)

    assert [match[0].hour for match in matches] == [17, 9]


@pytest.mark.parametrize(
    "phrase, expected",
    [
        ("end of the month", datetime(2026, 12, 31, 9)),
        ("end of the next month", datetime(2027, 1, 31, 9)),
        ("5pm end of the month", datetime(2026, 12, 31, 17)),
        ("end of the month at 5pm", datetime(2026, 12, 31, 17)),
        ("end of the year", datetime(2026, 12, 31, 10, 20, 30)),
        ("End of the Week", datetime(2026, 12, 25, 17)),
        ("end of the day", datetime(2026, 12, 23, 17)),
        ("end of the day tomorrow", datetime(2026, 12, 24, 17)),
        ("friday end of the day", datetime(2026, 12, 25, 17)),
    ],
)
def test_end_of_the(phrase, expected):
    result, context = pdt.Calendar().parseDT(phrase, SOURCE)

    assert result == expected
    assert context.hasDate

    text = f"Send it by the {phrase}, please"
    ((when, _, start, end, matched),) = pdt.Calendar().nlp(text, SOURCE)
    assert (when, matched) == (expected, phrase)
    assert text[start:end] == matched


@pytest.mark.parametrize("text", ["end of the road", "end of the monthly report"])
def test_end_of_the_other_words(text):
    result, context = pdt.Calendar().parseDT(text, SOURCE)

    assert result == SOURCE
    assert not context.hasDateOrTime


@pytest.mark.parametrize(
    "phrase, expected",
    [
        ("end of the month of March", datetime(2027, 3, 31, 10, 20, 30)),
        ("end of month of feb 2028", datetime(2028, 2, 29, 10, 20, 30)),
        ("end of the month of March at 5pm", datetime(2027, 3, 31, 17)),
    ],
)
def test_end_of_the_month_of(phrase, expected):
    assert pdt.Calendar().parseDT(phrase, SOURCE)[0] == expected

    ((when, _, _, _, matched),) = pdt.Calendar().nlp(f"By the {phrase}.", SOURCE)
    assert (when, matched) == (expected, phrase)


@pytest.mark.parametrize(
    "text",
    [
        "end of the month before last",
        "end of the week after next",
        "end of the month of our launch",
    ],
)
def test_end_of_another_period(text):
    assert not pdt.Calendar().parseDT(text, SOURCE)[1].hasDateOrTime
    assert not pdt.Calendar().nlp(text, SOURCE)


def test_end_of_the_week_after_something():
    text = "end of the week after the meeting"
    assert pdt.Calendar().parseDT(text, SOURCE)[0] == datetime(2026, 12, 25, 17)
