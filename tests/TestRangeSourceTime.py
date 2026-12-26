from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


def ranges(text):
    start, end, flag = pdt.Calendar().evalRanges(text, SOURCE.timetuple())
    return datetime(*start[:6]), datetime(*end[:6]), flag


@pytest.mark.parametrize('text', ['meeting 3pm - 5pm', '3pm - 5pm in room b', 'closed 15:00 - 17:00'])
def test_time_range_with_other_text(text):
    assert ranges(text) == (datetime(2026, 12, 23, 15), datetime(2026, 12, 23, 17), 2)


def test_date_range_with_other_text():
    assert ranges('holiday dec 25 - dec 28') == (
        datetime(2026, 12, 25, 14, 30, 15), datetime(2026, 12, 28, 14, 30, 15), 1)


@pytest.mark.parametrize('text', ['', 'hello world', 'tomorrow', '3pm', 'jan 5', '5 - apples'])
def test_no_range_keeps_source_time(text):
    assert ranges(text) == (SOURCE, SOURCE, 0)


def test_no_range_without_source_uses_local_time(monkeypatch):
    now = SOURCE.timetuple()
    monkeypatch.setattr(pdt.time, 'localtime', lambda: now)
    assert pdt.Calendar().evalRanges('hello world') == (now, now, 0)
