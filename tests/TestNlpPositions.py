# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


@pytest.mark.parametrize(
    "text",
    [
        "İstanbul tomorrow",
        "İZMİR at 5pm",
        "Meet in İstanbul on friday",
    ],
)
def test_match_is_cut_at_the_right_place(text):
    (match,) = pdt.Calendar().nlp(text, SOURCE)
    _, _, start, end, matched = match

    assert matched == text[start:end]
    assert matched in ("tomorrow", "at 5pm", "on friday")
