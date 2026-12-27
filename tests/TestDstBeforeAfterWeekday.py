# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

import time
from datetime import datetime

import pytest

from parsedatetime import Calendar


@pytest.mark.parametrize(
    "text, source, expected",
    [
        ("one day before monday", datetime(2026, 3, 7, 12), datetime(2026, 3, 1, 9)),
        ("3 days after friday", datetime(2026, 3, 5, 12), datetime(2026, 3, 9, 9)),
    ],
)
def test_offset_ignores_daylight_saving(monkeypatch, text, source, expected):
    # Fake a zone whose clocks jump forward on 8 March, so the test does not
    # depend on the time zone of the machine running it.
    def mktime(t):
        wall = datetime(*tuple(t)[:6])
        shift = 3600 if wall >= datetime(2026, 3, 8, 2) else 0
        return (wall - datetime(1970, 1, 1)).total_seconds() - shift

    monkeypatch.setattr(time, "mktime", mktime)

    result, _ = Calendar().parseDT(text, sourceTime=source)
    assert result == expected
