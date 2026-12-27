# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


@pytest.mark.parametrize(
    "phrase, expected",
    [
        ("end of this week", datetime(2026, 12, 25, 17)),
        ("end of next week", datetime(2027, 1, 1, 17)),
        ("end of last week", datetime(2026, 12, 18, 17)),
        ("by the end of next week", datetime(2027, 1, 1, 17)),
        ("end of next week at 3pm", datetime(2027, 1, 1, 15)),
    ],
)
def test_end_of_week(phrase, expected):
    result, context = pdt.Calendar().parseDT(phrase, SOURCE)

    assert result == expected
    assert context.hasDate
