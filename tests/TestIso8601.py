# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime, timedelta, timezone

import pytest

from parsedatetime import Calendar, Constants

REFERENCE = datetime(2026, 12, 23, 12)
WRITTEN = datetime(2020, 12, 13, 15, 45, 25)


def calendar(locale="en_US"):
    return Calendar(Constants(locale, usePyICU=False))


def offset(hours, minutes=0):
    return timezone(timedelta(hours=hours, minutes=minutes))


@pytest.mark.parametrize(
    "stamp, day",
    [
        ("20201213", datetime(2020, 12, 13, 12)),
        ("20200229", datetime(2020, 2, 29, 12)),
        ("19000301", datetime(1900, 3, 1, 12)),
        ("00010101", datetime(1, 1, 1, 12)),
        ("99991231", datetime(9999, 12, 31, 12)),
    ],
)
def test_basic_date_keeps_the_reference_clock(stamp, day):
    cal = calendar("en_AU")
    result, ctx = cal.parseDT(stamp, REFERENCE)
    assert result == day
    assert ctx == cal.parseDT("2020-12-13", REFERENCE)[1]
    parsed, flag = cal.parse(stamp, REFERENCE, version=1)
    assert flag == 1
    assert parsed[:6] == day.timetuple()[:6]
    assert parsed[6:8] == day.timetuple()[6:8]


@pytest.mark.parametrize(
    "stamp",
    ["20200230", "19000229", "20201301", "20200015", "20201200", "00001213"],
)
def test_invalid_basic_date_does_not_roll_over(stamp):
    cal = calendar()
    result, ctx = cal.parseDT(stamp, REFERENCE)
    assert result == REFERENCE
    assert not ctx.hasDateOrTime
    assert cal.parse(stamp, REFERENCE, version=1)[1] == 0
    assert not any(match[1].hasDateOrTime for match in cal.nlp(stamp, REFERENCE) or ())


@pytest.mark.parametrize(
    "text",
    [
        "x20201213",
        "20201213x",
        "id-20201213",
        "20201213-foo",
        "+20201213",
        "120201213",
        "202012130",
        "20201213.5",
        "20201213,5",
        "20201213:59",
        "20201213T",
        "٢٠٢٠١٢١٣",
        "2020١٢١٣",
    ],
)
def test_basic_date_is_not_part_of_an_identifier(text):
    cal = calendar()
    assert not cal.parseDT(text, REFERENCE)[1].hasDate
    assert not any(match[1].hasDate for match in cal.nlp(text, REFERENCE) or ())


def test_nlp_keeps_a_basic_date_and_a_clock_together():
    text = "Meet 20201213 at 15:45."
    (match,) = calendar("en_AU").nlp(text, REFERENCE)
    assert match[0] == datetime(2020, 12, 13, 15, 45)
    assert text[match[2] : match[3]] == match[4] == "20201213 at 15:45"


@pytest.mark.parametrize(
    "stamp, day",
    [
        ("2020-347", datetime(2020, 12, 12, 12)),
        ("2020-060", datetime(2020, 2, 29, 12)),
        ("1900-060", datetime(1900, 3, 1, 12)),
        ("2020-366", datetime(2020, 12, 31, 12)),
        ("2021-001", datetime(2021, 1, 1, 12)),
    ],
)
def test_ordinal_date_keeps_the_reference_clock(stamp, day):
    cal = calendar()
    result, ctx = cal.parseDT(stamp, REFERENCE)
    assert result == day
    assert ctx == cal.parseDT(day.date().isoformat(), REFERENCE)[1]
    parsed, flag = cal.parse(stamp, REFERENCE, version=1)
    assert flag == 1
    assert parsed.tm_yday == int(stamp[-3:])


@pytest.mark.parametrize("stamp", ["2020-000", "2021-366", "9999-367", "0000-001"])
def test_invalid_ordinal_date_does_not_roll_over(stamp):
    result, ctx = calendar().parseDT(stamp, REFERENCE)
    assert result == REFERENCE
    assert not ctx.hasDateOrTime


@pytest.mark.parametrize(
    "text", ["x2020-347", "id-2020-347", "2020-347-12", "2020-347.5", "2020-3478"]
)
def test_nlp_does_not_take_a_partial_ordinal_date(text):
    matches = calendar().nlp(text, REFERENCE) or ()
    assert all(match[4] != "2020-347" for match in matches)


def test_nlp_keeps_an_ordinal_date_and_a_clock_together():
    text = "Meet 2020-347 at 15:45."
    (match,) = calendar("en_AU").nlp(text, REFERENCE)
    assert match[0] == datetime(2020, 12, 12, 15, 45)
    assert text[match[2] : match[3]] == match[4] == "2020-347 at 15:45"


@pytest.mark.parametrize(
    "text",
    [
        "2020-12-13T15:45:25",
        "2020-12-13T15:45:25Z",
        "2020-12-13T15:45:25+01:00",
        "2020-12-13T15:45:25-0500",
        "2020-12-13T15:45:25+01",
        "2020-12-13T15:45:25.123Z",
        "2020-12-13T15:45:25,5",
        "2020-12-13t15:45:25z",
        "  2020-12-13T15:45:25Z  ",
        "20201213T154525",
        "20201213T154525Z",
        "  20201213t154525,5z  ",
    ],
)
def test_parse_keeps_the_date_and_time_as_written(text):
    time_struct, _ = calendar().parse(text, sourceTime=REFERENCE)
    assert datetime(*time_struct[:6]) == WRITTEN


@pytest.mark.parametrize("text", ["2020-12-13T15:45Z", "20201213T1545Z"])
def test_parse_without_seconds(text):
    time_struct, _ = calendar().parse(text, sourceTime=REFERENCE)
    assert datetime(*time_struct[:6]) == datetime(2020, 12, 13, 15, 45)


@pytest.mark.parametrize(
    "text, spaced",
    [
        ("2020-12-13T15:45:25Z", "2020-12-13 15:45:25"),
        ("2020-12-13T15:45", "2020-12-13 15:45"),
    ],
)
def test_context_is_the_same_as_for_the_spaced_form(text, spaced):
    assert (
        calendar().parseDT(text, REFERENCE)[1]
        == calendar().parseDT(spaced, REFERENCE)[1]
    )


def test_flag_style_result_is_a_date_and_time():
    _, flag = calendar().parseDT("2020-12-13T15:45:25Z", REFERENCE, version=1)
    assert flag == 3


@pytest.mark.parametrize(
    "text, expected_offset",
    [
        ("2020-12-13T15:45:25Z", timezone.utc),
        ("2020-12-13t15:45:25z", timezone.utc),
        ("2020-12-13T15:45:25+01:00", offset(1)),
        ("2020-12-13T15:45:25-0500", offset(-5)),
        ("2020-12-13T15:45:25+05:30", offset(5, 30)),
        ("2020-12-13T15:45:25-00:59", offset(0, -59)),
        ("2020-12-13T15:45:25+01", offset(1)),
        ("2020-12-13T15:45:25.123Z", timezone.utc),
        ("20201213T154525Z", timezone.utc),
        ("20201213t154525+0230", offset(2, 30)),
        ("20201213T154525.123-0059", offset(0, -59)),
    ],
)
def test_parseDT_uses_the_offset_in_the_string(text, expected_offset):
    result, _ = calendar().parseDT(text, REFERENCE)
    assert result == WRITTEN.replace(tzinfo=expected_offset)
    assert result.utcoffset() == expected_offset.utcoffset(None)


@pytest.mark.parametrize("zone", ["+00:60", "-0160", "+02:99"])
def test_parseDT_rejects_invalid_offset_minutes(zone):
    with pytest.raises(ValueError, match="offset minutes"):
        calendar().parseDT("2020-12-13T15:45:25" + zone, REFERENCE)


def test_parseDT_converts_to_the_given_tzinfo():
    result, _ = calendar().parseDT("2020-12-13T15:45:25Z", REFERENCE, tzinfo=offset(-5))
    assert result == datetime(2020, 12, 13, 10, 45, 25, tzinfo=offset(-5))
    assert result.utcoffset() == timedelta(hours=-5)

    result, _ = calendar().parseDT(
        "2020-12-13T15:45:25+01:00", REFERENCE, tzinfo=offset(9)
    )
    assert result == datetime(2020, 12, 13, 23, 45, 25, tzinfo=offset(9))


def test_parseDT_without_a_zone_in_the_string_labels_the_given_tzinfo():
    result, _ = calendar().parseDT("2020-12-13T15:45:25", REFERENCE, tzinfo=offset(-5))
    assert result == WRITTEN.replace(tzinfo=offset(-5))

    result, _ = calendar().parseDT("2020-12-13T15:45:25", REFERENCE)
    assert result == WRITTEN
    assert result.tzinfo is None


def test_other_text_does_not_get_an_offset():
    result, _ = calendar().parseDT("2020-12-13 15:45:25", REFERENCE)
    assert result == WRITTEN
    assert result.tzinfo is None


def test_in_another_locale():
    result, _ = calendar("de_DE").parseDT("2020-12-13T15:45:25Z", REFERENCE)
    assert result == WRITTEN.replace(tzinfo=timezone.utc)


@pytest.mark.parametrize(
    "text",
    [
        "meet 2020-12-13T15:45Z",
        "2020-12-13T",
        "2020-12-13T15",
        "2020-12-13T15:45:25Z and more",
        "20201213T154525Z and more",
        "2020-12-13T154525Z",
        "20201213T15:45:25Z",
    ],
)
def test_text_that_is_not_a_whole_iso_8601_string_is_left_alone(text):
    # These are not rewritten, so they keep the result they had before and
    # get no offset.
    result, _ = calendar().parseDT(text, REFERENCE)
    assert result.replace(tzinfo=None) != WRITTEN
    assert result.tzinfo is None


@pytest.mark.parametrize(
    "text",
    [
        "2020-12-13T24:00",
        "2020-12-13T24:00:00Z",
        "20201213T240000Z",
        "2020-12-13 24:00",
        "december 13 2020 at 24:00",
        "24:00 december 13 2020",
        "12/13/2020 24:00",
    ],
)
def test_2400_is_midnight_at_the_end_of_the_day(text):
    result, _ = calendar().parseDT(text, REFERENCE)
    assert result.replace(tzinfo=None) == datetime(2020, 12, 14)


def test_2400_on_new_years_eve_is_in_the_next_year():
    time_struct, _ = calendar().parse("2020-12-31 24:00", sourceTime=REFERENCE)
    assert datetime(*time_struct[:6]) == datetime(2021, 1, 1)
    assert (time_struct.tm_wday, time_struct.tm_yday) == (4, 1)


def test_2400_on_the_last_day_of_the_calendar_stays_on_that_day():
    result, _ = calendar().parseDT("9999-12-31 24:00", REFERENCE)
    assert result.replace(tzinfo=None) == datetime(9999, 12, 31)


@pytest.mark.parametrize(
    "text, days",
    [
        ("24:00", 0),
        ("at 24:00", 0),
        ("at 2400", 0),
        ("today 24:00", 0),
        ("tomorrow 24:00", 1),
    ],
)
def test_2400_without_a_written_date_is_the_start_of_the_day(text, days):
    result, _ = calendar().parseDT(text, REFERENCE)
    expected = datetime(REFERENCE.year, REFERENCE.month, REFERENCE.day)
    assert result.replace(tzinfo=None) == expected + timedelta(days=days)


def test_a_later_time_replaces_2400_and_stays_on_the_written_date():
    result, _ = calendar().parseDT("december 13 2020 24:00 - 02:00", REFERENCE)
    assert result.replace(tzinfo=None) == datetime(2020, 12, 13, 2)


@pytest.mark.parametrize(
    "text",
    [
        "24:00 - 02:00",
        "december 13 2020 24:00 - 02:00",
    ],
)
def test_a_range_that_starts_at_2400_starts_at_the_start_of_the_day(text):
    start, end, _ = calendar().evalRanges(text, REFERENCE.timetuple())
    assert (start.tm_hour, end.tm_hour) == (0, 2)
    assert start.tm_mday == end.tm_mday


@pytest.mark.parametrize(
    "text, start_day, end_day",
    [
        ("december 13 2020 02:00 - 24:00", (2020, 12, 13), (2020, 12, 14)),
        ("02:00 - 24:00 december 13 2020", (2020, 12, 13), (2020, 12, 14)),
        (
            "02:00 - 24:00",
            REFERENCE.timetuple()[:3],
            (REFERENCE + timedelta(days=1)).timetuple()[:3],
        ),
    ],
)
def test_a_range_that_ends_at_2400_ends_after_a_written_date(text, start_day, end_day):
    start, end, _ = calendar().evalRanges(text, REFERENCE.timetuple())
    assert start[:4] == start_day + (2,)
    assert end[:4] == end_day + (0,)


@pytest.mark.parametrize(
    "text, start, days",
    [
        ("00:00 - 24:00", REFERENCE, 1),
        ("00:00 - 24:00:00", REFERENCE, 1),
        ("24:00 - 24:00", REFERENCE, 1),
        ("today 00:00 - 24:00", REFERENCE, 1),
        ("tomorrow 00:00 - 24:00", REFERENCE + timedelta(days=1), 1),
        ("friday 00:00 - 24:00", REFERENCE + timedelta(days=2), 1),
        ("december 13 2020 00:00 - 24:00", WRITTEN, 1),
        ("00:00 - 00:00", REFERENCE, 0),
    ],
)
def test_midnight_to_end_of_day_range(text, start, days):
    first, last, flag = calendar().evalRanges(text, REFERENCE.timetuple())
    start = start.replace(hour=0, minute=0, second=0)
    assert (datetime(*first[:6]), datetime(*last[:6]), flag) == (
        start,
        start + timedelta(days=days),
        2,
    )


@pytest.mark.parametrize(
    "text, expected",
    [
        ("24:00 2 days after december 13 2020", datetime(2020, 12, 16)),
        ("2 days after december 13 2020 24:00", datetime(2020, 12, 16)),
        ("2 days after december 13 2020 at 24:00", datetime(2020, 12, 16)),
        ("24:00 3 days before 2020-12-13", datetime(2020, 12, 11)),
        ("3 days before 2020-12-13 24:00", datetime(2020, 12, 11)),
        ("24:00 a week after 12/13/2020", datetime(2020, 12, 21)),
        ("a week after 12/13/2020 24:00", datetime(2020, 12, 21)),
    ],
)
def test_2400_with_a_written_date_and_an_offset_moves_once(text, expected):
    # the offset counts from the end of the written day, wherever "24:00"
    # is in the text, and the day is added once and not once for each parse
    result, _ = calendar().parseDT(text, REFERENCE)
    assert result.replace(tzinfo=None) == expected


@pytest.mark.parametrize(
    "text",
    [
        "24:00 2 days after tomorrow",
        "24:00 3 days before friday",
        "24:00 a week after next monday",
        "2 days after tomorrow 24:00",
    ],
)
def test_2400_without_a_written_date_is_read_as_0000(text):
    result, _ = calendar().parseDT(text, REFERENCE)
    expected, _ = calendar().parseDT(text.replace("24:00", "00:00"), REFERENCE)
    assert result == expected


@pytest.mark.parametrize(
    "stamp",
    [
        "2020-12-13T15:45",
        "2020-12-13T15:45:25Z",
        "2020-12-13T15:45:25.123+05:30",
        "2020-12-13t15:45:25-0500",
        "20201213T1545",
        "20201213t154525-0500",
    ],
)
def test_nlp_keeps_an_iso_timestamp_as_one_match(stamp):
    cal = calendar()
    expected, flags = cal.parse(stamp, REFERENCE)
    text = "Logged " + stamp + "; retry tomorrow."
    first, second = cal.nlp(text, REFERENCE)
    assert first == (datetime(*expected[:6]), flags, 7, 7 + len(stamp), stamp)
    assert text[second[2] : second[3]] == second[4] == "tomorrow"
    assert second[0] == datetime(2026, 12, 24, 9)

    # The full ISO string is also a single group, not just its year as a clock.
    assert cal.nlp(stamp, REFERENCE) == (
        (datetime(*expected[:6]), flags, 0, len(stamp), stamp),
    )


@pytest.mark.parametrize("first", ["2027-01-02T09:30", "20270102T0930"])
def test_nlp_keeps_adjacent_iso_timestamps_separate(first):
    second = "2027-02-03T11:00Z"
    text = f"{first} {second}"
    matches = calendar("en_AU").nlp(text, REFERENCE)
    assert [(m[0], m[4]) for m in matches] == [
        (datetime(2027, 1, 2, 9, 30), first),
        (datetime(2027, 2, 3, 11), second),
    ]
    assert all(text[m[2] : m[3]] == m[4] for m in matches)


@pytest.mark.parametrize(
    "text, stamp",
    [
        ("x2020-12-13T15:45", "2020-12-13T15:45"),
        ("2020-12-13T15:45+05:3", "2020-12-13T15:45"),
        ("x20201213T1545", "20201213T1545"),
        ("20201213T1545+05:3", "20201213T1545"),
    ],
)
def test_nlp_does_not_take_a_partial_iso_timestamp(text, stamp):
    matches = calendar().nlp(text, REFERENCE) or ()
    assert all(match[4] != stamp for match in matches)
