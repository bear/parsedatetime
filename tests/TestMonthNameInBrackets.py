# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test month-name dates written right after an opening bracket.
"""

from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 14, 30, 15)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("December 5", datetime(2027, 12, 5, 14, 30, 15)),
        ("December 5, 2027", datetime(2027, 12, 5, 14, 30, 15)),
        ("5 December 2027", datetime(2027, 12, 5, 14, 30, 15)),
        ("5th of May", datetime(2027, 5, 5, 14, 30, 15)),
        ("25-Dec-2027", datetime(2027, 12, 25, 14, 30, 15)),
        ("May 2028", datetime(2028, 5, 1, 14, 30, 15)),
        ("December 5 at 5pm", datetime(2027, 12, 5, 17)),
    ],
)
@pytest.mark.parametrize("brackets", ["()", "[]"])
def test_date_in_brackets(brackets, text, expected):
    calendar = pdt.Calendar(pdt.Constants(usePyICU=False))
    in_brackets = text.join(brackets)

    assert calendar.parseDT(in_brackets, SOURCE) == calendar.parseDT(text, SOURCE)
    assert calendar.parseDT(in_brackets, SOURCE)[0] == expected

    sentence = f"The launch {in_brackets} is public"
    (match,) = calendar.nlp(sentence, SOURCE)
    assert match[0] == expected
    assert match[4] == text
    assert sentence[match[2] : match[3]] == text


def test_date_in_brackets_in_german():
    calendar = pdt.Calendar(pdt.Constants("de_DE", usePyICU=False))

    result, _ = calendar.parseDT("(5. Mai 2027)", SOURCE)

    assert result == calendar.parseDT("5. Mai 2027", SOURCE)[0]


@pytest.mark.parametrize("text", ["(5)", "(2027)", "mayor (5) decides", "f(dec5)"])
def test_brackets_without_a_date(text):
    calendar = pdt.Calendar(pdt.Constants(usePyICU=False))

    _, context = calendar.parseDT(text, SOURCE)

    assert not context.hasDate
