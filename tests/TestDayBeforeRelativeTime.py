# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test a day in front of a time that is relative to another one, as in "tomorrow
30 minutes before 5pm", or that follows a modifier, as in "tomorrow after 5pm"
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 30, 10, 20, 30)


def calendar(locale="en_US"):
    return pdt.Calendar(pdt.Constants(locale, usePyICU=False))


@pytest.mark.parametrize(
    "locale, phrase, expected",
    [
        ("en_US", "tomorrow 30 minutes before 5pm", datetime(2026, 12, 31, 16, 30)),
        ("en_US", "tomorrow 2 hours before noon", datetime(2026, 12, 31, 10)),
        ("en_US", "tomorrow, 2 hours after noon", datetime(2026, 12, 31, 14)),
        ("en_US", "tomorrow an hour from midnight", datetime(2026, 12, 31, 1)),
        ("en_US", "tomorrow 1h30m before 17:00", datetime(2026, 12, 31, 15, 30)),
        (
            "en_US",
            "tomorrow 1 hour and 30 minutes before noon",
            datetime(2026, 12, 31, 10, 30),
        ),
        ("en_US", "day after tomorrow 1 hour after 5pm", datetime(2027, 1, 1, 18)),
        ("en_US", "yesterday 1 hour after noon", datetime(2026, 12, 29, 13)),
        ("en_US", "yesterday 1 hour before midnight", datetime(2026, 12, 29, 23)),
        ("en_US", "tomorrow 2 hours after 11pm", datetime(2027, 1, 1, 1)),
        ("en_US", "today 15 minutes before 5pm", datetime(2026, 12, 30, 16, 45)),
        ("de_DE", "morgen 2 stunden vor mittag", datetime(2026, 12, 31, 10)),
        ("nl_NL", "morgen 2 uur voor 17:00", datetime(2026, 12, 31, 15)),
    ],
)
def test_day_keeps_the_relative_time(locale, phrase, expected):
    result, context = calendar(locale).parseDT(phrase, SOURCE)

    assert result == expected
    assert context.hasDate and context.hasTime


@pytest.mark.parametrize("duration", ["30 minutes", "2 hours", "1 hour and 5 minutes"])
@pytest.mark.parametrize("relation", ["before", "after", "from"])
@pytest.mark.parametrize("time", ["noon", "midnight", "5pm", "17:00"])
def test_day_word_reads_like_the_weekday(duration, relation, time):
    # 31 December 2026 is a Thursday
    text = f"{duration} {relation} {time}"
    cal = calendar()

    assert (
        cal.parseDT(f"tomorrow {text}", SOURCE)[0]
        == cal.parseDT(f"thursday {text}", SOURCE)[0]
    )


def test_nlp_keeps_the_relative_time():
    text = "Call me tomorrow 30 minutes before 5pm, please"
    (match,) = calendar().nlp(text, SOURCE)

    assert match[0] == datetime(2026, 12, 31, 16, 30)
    assert match[4] == "tomorrow 30 minutes before 5pm"


@pytest.mark.parametrize("start_from_source", [False, True])
def test_day_without_a_relative_time_is_unchanged(start_from_source):
    cal = calendar()
    cal.ptc.StartTimeFromSourceTime = start_from_source
    start = (10, 20, 30) if start_from_source else (9,)

    assert cal.parseDT("tomorrow", SOURCE)[0] == datetime(2026, 12, 31, *start)
    assert cal.parseDT("2 days after tomorrow", SOURCE)[0] == datetime(
        2027, 1, 2, *start
    )


@pytest.mark.parametrize(
    "locale, phrase, expected",
    [
        ("en_US", "tomorrow after 5pm", datetime(2026, 12, 31, 17)),
        ("en_US", "tomorrow before noon", datetime(2026, 12, 31, 12)),
        ("en_US", "tomorrow, after 17:30", datetime(2026, 12, 31, 17, 30)),
        ("en_US", "today before 5pm", datetime(2026, 12, 30, 17)),
        ("en_US", "yesterday after lunch", datetime(2026, 12, 29, 12)),
        ("en_US", "day after tomorrow after 5pm", datetime(2027, 1, 1, 17)),
        ("fr_FR", "demain avant midi", datetime(2026, 12, 31, 12)),
        ("nl_NL", "morgen na 17:00", datetime(2026, 12, 31, 17)),
    ],
)
def test_day_keeps_the_time_after_a_modifier(locale, phrase, expected):
    result, context = calendar(locale).parseDT(phrase, SOURCE)

    assert result == expected
    assert context.hasDate and context.hasTime


@pytest.mark.parametrize("relation", ["before", "after", "from"])
@pytest.mark.parametrize("time", ["noon", "midnight", "5pm", "17:00"])
def test_day_word_with_a_time_reads_like_the_weekday(relation, time):
    # 31 December 2026 is a Thursday
    text = f"{relation} {time}"
    cal = calendar()

    assert (
        cal.parseDT(f"tomorrow {text}", SOURCE)[0]
        == cal.parseDT(f"thursday {text}", SOURCE)[0]
    )


def test_nlp_keeps_the_time_after_a_modifier():
    text = "Call me tomorrow after 5pm, please"
    (match,) = calendar().nlp(text, SOURCE)

    assert match[0] == datetime(2026, 12, 31, 17)
    assert match[4] == "tomorrow after 5pm"
