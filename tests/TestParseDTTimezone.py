from datetime import datetime, time, timedelta, timezone

import pytest

from parsedatetime import Calendar

# These two zones never share a calendar date, so whatever the local time zone
# of the machine is, at least one of them differs from it.
ZONES = [timezone(timedelta(hours=14)), timezone(timedelta(hours=-12))]


@pytest.mark.parametrize("tz", ZONES)
@pytest.mark.parametrize("text, delta", [
    ("now", timedelta(0)),
    ("in 2 hours", timedelta(hours=2)),
    ("3 days ago", timedelta(days=-3)),
])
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
