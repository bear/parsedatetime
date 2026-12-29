# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

from parsedatetime import VERSION_FLAG_STYLE, Calendar, Constants

SOURCE = datetime(2026, 12, 23, 10, 20, 30)


def nlp(text, locale="en_US"):
    matches = Calendar(Constants(locale, usePyICU=False)).nlp(text, SOURCE)
    for _, _, start, end, matched in matches:
        assert matched == text[start:end]
    return [(match[0], match[4]) for match in matches]


# nlp() marks dates, times and units with 1, 2 and 3 to find the "on", "at" or
# "in" before them. Those digits in the text itself are not such marks.
@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "Call me in 2 hours, the meeting is at 5pm",
            [
                (datetime(2026, 12, 23, 12, 20, 30), "in 2 hours"),
                (datetime(2026, 12, 23, 17), "at 5pm"),
            ],
        ),
        (
            "In 30 days the lease ends, so call them in 5 minutes",
            [
                (datetime(2027, 1, 22, 10, 20, 30), "In 30 days"),
                (datetime(2026, 12, 23, 10, 25, 30), "in 5 minutes"),
            ],
        ),
        (
            "Meet at 2pm and leave at 5pm",
            [
                (datetime(2026, 12, 23, 14), "at 2pm"),
                (datetime(2026, 12, 23, 17), "at 5pm"),
            ],
        ),
        (
            "Closed on 1 january, open again on monday",
            [
                (datetime(2027, 1, 1, 10, 20, 30), "on 1 january"),
                (datetime(2026, 12, 28, 10, 20, 30), "on monday"),
            ],
        ),
    ],
)
def test_a_match_does_not_start_at_an_earlier_number(text, expected):
    assert nlp(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("in 1 hour and 30 minutes", datetime(2026, 12, 23, 11, 50, 30)),
        ("in 2 hours and 30 minutes", datetime(2026, 12, 23, 12, 50, 30)),
        ("In 2 Hours AND 30 Minutes", datetime(2026, 12, 23, 12, 50, 30)),
        ("in 1 day, 2 hours and 5 minutes", datetime(2026, 12, 24, 12, 25, 30)),
        ("in 2 weeks and 3 days at 5pm", datetime(2027, 1, 9, 17)),
    ],
)
def test_a_duration_after_in_is_one_match(text, expected):
    assert nlp("We start " + text + ", ok?") == [(expected, text)]


@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "in 5 minutes, 10 minutes and 15 minutes",
            ["in 5 minutes", "10 minutes", "15 minutes"],
        ),
        ("in 5 minutes and 2 hours", ["in 5 minutes", "2 hours"]),
        ("in 2 hours, in 5 minutes", ["in 2 hours", "in 5 minutes"]),
        ("in 2 hours or 30 minutes", ["in 2 hours", "30 minutes"]),
        (
            "in 2 hours and 30 minutes before noon",
            ["in 2 hours", "30 minutes before noon"],
        ),
        ("in 1 day, 2 hours 5 minutes ago", ["in 1 day", "2 hours 5 minutes ago"]),
        ("in 2 weeks, day after tomorrow", ["in 2 weeks", "day after tomorrow"]),
        ("in -2 hours and 30 minutes", ["in -2 hours", "30 minutes"]),
        ("-2 hours and 30 minutes", ["-2 hours", "30 minutes"]),
        ("In the last 2 weeks, 3 days were lost", ["last 2 weeks", "3 days"]),
        ("down for the last 2 days and 3 hours", ["last 2 days", "3 hours"]),
        ("3 days and 2 hours prior to launch", ["3 days", "2 hours prior"]),
        ("7000 years and 2 days before friday", ["7000 years", "2 days before friday"]),
    ],
)
def test_separate_durations_stay_apart(text, expected):
    assert [matched for _, matched in nlp(text)] == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("il y a 2 jours et 3 heures", ["il y a 2 jours", "3 heures"]),
        ("à 10h, 30 minutes avant le film", ["10h", "30 minutes avant"]),
    ],
)
def test_separate_durations_stay_apart_in_french(text, expected):
    assert [matched for _, matched in nlp(text, "fr_FR")] == expected


@pytest.mark.parametrize("start", ["2 hours", "in 1 hour", "in 2 hours"])
def test_a_duration_is_not_longer_than_parse_accepts(start):
    text = start + " and" * 400 + " 30 minutes"
    assert [matched for _, matched in nlp(text)] == [start, "30 minutes"]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("in 1 hour and 30 minutes at 5pm", ["in 1 hour", "30 minutes at 5pm"]),
        ("tomorrow in 1 hour and 30 minutes", ["tomorrow in 1 hour", "30 minutes"]),
    ],
)
def test_the_parse_limit_counts_the_text_next_to_the_duration(text, expected):
    calendar = Calendar()
    calendar.max_parse_length = 30
    assert [match[4] for match in calendar.nlp(text, SOURCE)] == expected


def test_a_duration_without_a_parse_limit():
    calendar = Calendar()
    calendar.max_parse_length = None
    text = "in 1 hour" + " and" * 400 + " 30 minutes"
    (match,) = calendar.nlp(text, SOURCE)
    assert match[0] == datetime(2026, 12, 23, 11, 50, 30)
    assert match[4] == text


@pytest.mark.parametrize(
    "left, right, start, end",
    [
        (
            "23 December 2026 24:00",
            "02:00",
            datetime(2026, 12, 23),
            datetime(2026, 12, 23, 2),
        ),
        (
            "on December 31 2020 at 24:00",
            "02:30",
            datetime(2020, 12, 31),
            datetime(2020, 12, 31, 2, 30),
        ),
        (
            "2020-12-31 23:00",
            "02:00",
            datetime(2020, 12, 31, 23),
            datetime(2021, 1, 1, 2),
        ),
        ("12/31/2020 00:00", "24:00", datetime(2020, 12, 31), datetime(2021, 1, 1)),
        (
            "01/01/1901 23:00",
            "01:00",
            datetime(1901, 1, 1, 23),
            datetime(1901, 1, 2, 1),
        ),
        ("12/31/3500 12:00", "24:00", datetime(3500, 12, 31, 12), datetime(3501, 1, 1)),
        (
            "12/31/9999 23:00",
            "01:00",
            datetime(9999, 12, 31, 23),
            datetime(9999, 12, 31, 1),
        ),
    ],
)
def test_a_time_range_keeps_the_written_date_and_both_matches(left, right, start, end):
    assert nlp(f"{left} - {right}, then 4pm") == [
        (start, left),
        (end, right),
        (datetime(2026, 12, 23, 16), "4pm"),
    ]


def test_a_second_written_date_is_independent():
    assert nlp("2020-12-31 24:00 - 01/02/2021 02:00") == [
        (datetime(2021, 1, 1), "2020-12-31 24:00"),
        (datetime(2021, 1, 2, 2), "01/02/2021 02:00"),
    ]


def test_a_later_time_outside_a_range_still_uses_the_source():
    assert nlp("December 13 2020 24:00, then 02:00") == [
        (datetime(2020, 12, 14), "December 13 2020 24:00"),
        (datetime(2026, 12, 23, 2), "02:00"),
    ]


@pytest.mark.parametrize("gap", ["-", " -"])
def test_an_offset_is_not_a_time_range(gap):
    assert nlp(f"2020-12-31 23:00{gap}05:00") == [
        (datetime(2020, 12, 31, 23), "2020-12-31 23:00"),
        (datetime(2026, 12, 23, 5), "05:00"),
    ]


def test_a_range_longer_than_the_parse_limit_stays_separate():
    calendar = Calendar(Constants("en_US", usePyICU=False))
    calendar.max_parse_length = 8
    start, end = calendar.nlp("5/5 9:00 - 01:00:00", SOURCE)
    assert start[0] == datetime(2027, 5, 5, 9)
    assert end[0] == datetime(2026, 12, 23, 1)


def test_a_range_after_a_named_month_keeps_both_positions():
    calendar = Calendar(Constants("en_US", usePyICU=False))
    text = "Arrive on 23rd May 2017 14:00-16:00"
    assert calendar.nlp(text, SOURCE, VERSION_FLAG_STYLE) == (
        (datetime(2017, 5, 23, 14), 3, 7, 29, "on 23rd May 2017 14:00"),
        (datetime(2017, 5, 23, 16), 2, 30, 35, "16:00"),
    )


@pytest.mark.parametrize(
    "text, locale, expected",
    [
        ("1 hour and 30 minutes ago", "en_US", datetime(2026, 12, 23, 8, 50, 30)),
        ("1 hour, 30 minutes ago", "en_US", datetime(2026, 12, 23, 8, 50, 30)),
        ("1h and 5m ago", "en_US", datetime(2026, 12, 23, 9, 15, 30)),
        ("1 year and 2 months ago", "en_US", datetime(2025, 10, 23, 10, 20, 30)),
        (
            "2 Days, 3 hours and 5 minutes ago",
            "en_US",
            datetime(2026, 12, 21, 7, 15, 30),
        ),
        (
            "2 days, 3 hours 5 minutes ago",
            "en_US",
            datetime(2026, 12, 21, 7, 15, 30),
        ),
        ("2 uur en 30 minuten geleden", "nl_NL", datetime(2026, 12, 23, 7, 50, 30)),
        ("2 horas e 30 minutos atrás", "pt_BR", datetime(2026, 12, 23, 7, 50, 30)),
        ("2 часа и 30 минут назад", "ru_RU", datetime(2026, 12, 23, 7, 50, 30)),
    ],
)
def test_a_duration_before_ago_is_one_match(text, locale, expected):
    assert nlp("? " + text + ", ok?", locale) == [(expected, text)]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("1 hour, 2 hours ago", ["1 hour", "2 hours ago"]),
        ("30 minutes and 1 hour ago", ["30 minutes", "1 hour ago"]),
        ("1 hour or 30 minutes ago", ["1 hour", "30 minutes ago"]),
        ("in 1 hour and 30 minutes ago", ["in 1 hour", "30 minutes ago"]),
        ("-2 hours and 30 minutes ago", ["-2 hours", "30 minutes ago"]),
        ("2 hours. 30 minutes ago", ["2 hours", "30 minutes ago"]),
        ("5 days, 2 hours, 1 hour ago", ["5 days", "2 hours", "1 hour ago"]),
        (
            "1 hour and" + " and" * 400 + " 30 minutes ago",
            ["1 hour", "30 minutes ago"],
        ),
    ],
)
def test_separate_durations_before_ago_stay_apart(text, expected):
    assert [matched for _, matched in nlp(text)] == expected
