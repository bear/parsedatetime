# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2013, 6, 15, 12, 30, 45)


@pytest.mark.parametrize(
    "phrase",
    [
        "feb 30",
        "February 30th, 2014",
        "31 april",
        "02/30/2014",
        "13/45",
    ],
)
def test_invalid_date_keeps_source_time(phrase):
    result, context = pdt.Calendar().parse(phrase, SOURCE)

    assert datetime(*result[:6]) == SOURCE
    assert not context.hasDateOrTime


@pytest.mark.parametrize("phrase", ["feb 30 at 5pm", "5pm on 02/30/2014"])
def test_time_next_to_invalid_date_uses_source_day(phrase):
    result, context = pdt.Calendar().parse(phrase, SOURCE)

    assert datetime(*result[:6]) == datetime(2013, 6, 15, 17)
    assert context.hasTime and not context.hasDate


@pytest.mark.parametrize("phrase", ["feb 30 24:00", "02/30/2014 24:00"])
def test_invalid_date_does_not_move_midnight_to_the_next_day(phrase):
    result, context = pdt.Calendar().parse(phrase, SOURCE)

    assert datetime(*result[:6]) == datetime(2013, 6, 15)
    assert context.hasTime and not context.hasDate
    assert not context.dateWritten
