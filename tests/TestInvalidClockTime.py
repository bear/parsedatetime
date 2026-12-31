# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 1, 31, 12, 0)


@pytest.mark.parametrize(
    "phrase",
    [
        "24:01",
        "24:59",
        "24:00:01",
        "24:01 pm",
        "25:00",
        "23:60",
    ],
)
def test_invalid_clock_time_keeps_source_time(phrase):
    result, context = pdt.Calendar().parse(phrase, SOURCE)

    assert datetime(*result[:6]) == SOURCE
    assert not context.hasTime


def test_invalid_clock_time_keeps_written_date():
    result, context = pdt.Calendar().parse("2026-02-15 24:01", SOURCE)

    assert datetime(*result[:6]) == datetime(2026, 2, 15, 12, 0)
    assert context.hasDate and not context.hasTime


def test_midnight_at_end_of_day_still_parses():
    result, context = pdt.Calendar().parse("2026-01-31 24:00", SOURCE)

    assert datetime(*result[:6]) == datetime(2026, 2, 1, 0, 0)
    assert context.hasDate and context.hasTime
