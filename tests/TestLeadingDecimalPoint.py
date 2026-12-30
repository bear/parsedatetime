# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


@pytest.mark.parametrize(
    "text, full",
    [
        (".5 hours", "0.5 hours"),
        (".5h", "0.5h"),
        ("in .25 hours", "in 0.25 hours"),
        (".5 hours ago", "0.5 hours ago"),
        ("-.5 hours", "-0.5 hours"),
        (".5 days from tomorrow", "0.5 days from tomorrow"),
        ("1 day .5 hours ago", "1 day 0.5 hours ago"),
    ],
)
def test_quantity_without_a_leading_zero(text, full):
    calendar = pdt.Calendar()

    result, context = calendar.parseDT(text, SOURCE)

    assert result != SOURCE
    assert (result, context) == calendar.parseDT(full, SOURCE)


def test_nlp_includes_the_decimal_point():
    (match,) = pdt.Calendar().nlp("wait .5 hours", SOURCE)

    assert match[0] == datetime(2026, 12, 23, 15, 0, 15)
    assert match[2:] == (5, 13, ".5 hours")
