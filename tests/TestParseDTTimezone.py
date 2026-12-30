# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime, time, timedelta, timezone

import pytest

from parsedatetime import Calendar

# These two zones never share a calendar date, so whatever the local time zone
# of the machine is, at least one of them differs from it.
ZONES = [timezone(timedelta(hours=14)), timezone(timedelta(hours=-12))]


@pytest.mark.parametrize("tz", ZONES)
@pytest.mark.parametrize(
    "text, delta",
    [
        ("now", timedelta(0)),
        ("in 2 hours", timedelta(hours=2)),
        ("3 days ago", timedelta(days=-3)),
    ],
)
def test_default_source_time_is_now_in_tzinfo(tz, text, delta):
    # the parsed time has one-second resolution; allow a second of slack so a
    # second boundary between the two clock reads cannot fail the test
    before = datetime.now(tz) - timedelta(seconds=1)
    result, _ = Calendar().parseDT(text, tzinfo=tz)
    after = datetime.now(tz)
    assert before + delta <= result <= after + delta


@pytest.mark.parametrize("tz", ZONES)
def test_relative_day_uses_the_date_in_tzinfo(tz):
    before = datetime.now(tz)
    result, _ = Calendar().parseDT("tomorrow", tzinfo=tz)
    after = datetime.now(tz)
    day = timedelta(days=1)
    assert result.date() in ((before + day).date(), (after + day).date())


@pytest.mark.parametrize("tz", ZONES)
def test_explicit_source_time_is_not_converted(tz):
    source = datetime(2020, 6, 15, 12, 30)
    result, _ = Calendar().parseDT("in 2 hours", sourceTime=source, tzinfo=tz)
    assert result == datetime(2020, 6, 15, 14, 30, tzinfo=tz)


@pytest.mark.parametrize("tz", [None, *ZONES])
def test_time_only_source_uses_today_in_requested_zone(tz):
    before = datetime.now(tz).date()
    result, _ = Calendar().parseDT("in 2 hours", sourceTime=time(23, 15), tzinfo=tz)
    after = datetime.now(tz).date()
    assert result.date() - timedelta(days=1) in (before, after)
    assert result.time() == time(1, 15)
    assert result.tzinfo == tz


def test_default_source_time_without_tzinfo_is_local():
    # the result has whole seconds, and time.localtime() can read a clock that
    # is a few milliseconds behind the one datetime.now() reads
    before = datetime.now().replace(microsecond=0) - timedelta(seconds=1)
    result, _ = Calendar().parseDT("now")
    assert before <= result <= datetime.now()


@pytest.mark.parametrize(
    "text",
    [
        "2022-03-03 18:00 UTC",
        "2022-03-03 18:00 gmt",
        "2022-03-03 18:00Z",
        "2022-03-03 18:00:00 Z",
    ],
)
def test_written_utc_time(text):
    result, _ = Calendar().parseDT(text)
    assert result == datetime(2022, 3, 3, 18, tzinfo=timezone.utc)


def test_relative_date_with_utc_time_converts_to_requested_zone():
    zone = timezone(timedelta(hours=9))
    result, flag = Calendar().parseDT(
        "next tuesday 18:00 UTC", datetime(2022, 3, 23), zone, version=1
    )
    assert result == datetime(2022, 3, 30, 3, tzinfo=zone)
    assert result.tzinfo == zone
    assert flag == 3


@pytest.mark.parametrize(
    "text",
    ["2022-03-03 UTC", "18:00 EST", "18:00 UTC+2", "in 2 hours UTC", "25:80 UTC"],
)
def test_no_implicit_zone_without_a_clock_and_utc_suffix(text):
    result, _ = Calendar().parseDT(text)
    assert result.tzinfo is None


@pytest.mark.parametrize(
    "text, day",
    [
        ("6pm UTC", 4),
        ("6:00 PM GMT", 4),
        ("6:00 p.m. GMT", 4),
        ("6P.M. UTC tomorrow", 5),
        ("March 3 2022 6:00 pm Z", 4),
        ("2022-03-03T18:00 UTC", 4),
        ("2022-03-03T18:00:00 GMT", 4),
        ("18:00 UTC, please", 4),
        ("Meet at 18:00 UTC?", 4),
        ("See you at 6pm GMT!", 4),
        ("Meeting (18:00Z)", 4),
        ("[18:00Z] Meeting", 4),
        ("meet at 18:00 UTC tomorrow", 5),
        ("18:00 UTC on friday", 5),
        ("6pm GMT tomorrow", 5),
        ("Times in UTC, meet at 18:00 UTC", 4),
        ("tomorrow in room Z at 6pm GMT", 5),
    ],
)
def test_utc_clock_in_context(text, day):
    zone = timezone(timedelta(hours=9))
    result, _ = Calendar().parseDT(text, datetime(2022, 3, 3, 9, 15), zone)
    assert result == datetime(2022, 3, day, 3, tzinfo=zone)


@pytest.mark.parametrize("source", [None, time(9, 15)])
def test_utc_clock_uses_utc_date(monkeypatch, source):
    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2022, 3, 3, 1, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr("parsedatetime.datetime.datetime", FixedClock)
    zone = timezone(timedelta(hours=-12))
    result, _ = Calendar().parseDT("18:00 UTC", sourceTime=source, tzinfo=zone)
    assert result == datetime(2022, 3, 3, 6, tzinfo=zone)
