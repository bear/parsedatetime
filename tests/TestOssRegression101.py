# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

from parsedatetime import Calendar


def test_adjacent_dates():
    calendar = Calendar()
    start = datetime(2013, 8, 1, 21, 25).timetuple()

    matches = calendar.nlp("remind me today tomorrow", start)
    assert [(dt, begin, end, text) for dt, _, begin, end, text in matches] == [
        (datetime(2013, 8, 1, 9), 10, 15, "today"),
        (datetime(2013, 8, 2, 9), 16, 24, "tomorrow"),
    ]

    matches = calendar.nlp("10/11/12 11/12/13 12/13/14", start)
    assert [(dt, begin, end, text) for dt, _, begin, end, text in matches] == [
        (datetime(2012, 10, 11, 21, 25), 0, 8, "10/11/12"),
        (datetime(2013, 11, 12, 21, 25), 9, 17, "11/12/13"),
        (datetime(2014, 12, 13, 21, 25), 18, 26, "12/13/14"),
    ]

    phrase = "Monday August 5th at 9PM"
    assert [match[4] for match in calendar.nlp(phrase, start)] == [phrase]
