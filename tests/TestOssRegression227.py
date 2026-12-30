# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import parsedatetime as pdt


def test_past_five_years():
    cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))
    reference = datetime(2026, 12, 23, 10)

    result, _ = cal.parseDT("past 5 years", reference)

    assert result == datetime(2021, 12, 23, 9)


def test_past_outside_relative_units():
    cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))
    reference = datetime(2026, 12, 23, 10)
    assert cal.parseDT("past noon", reference)[0] == datetime(2026, 12, 23, 12)
    assert cal.parseDT("call me past midnight", reference)[0] == datetime(2026, 12, 23)
    assert not cal.parseDT("half past five", reference)[1].hasDateOrTime
    matches = cal.nlp("the meeting was an hour past due tomorrow", reference)
    assert matches[0][4].strip() == "an hour"
    assert matches[0][0] == datetime(2026, 12, 23, 11)
