# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
The number-word pattern is built by merging shared prefixes. It must match
exactly what an alternation of the same words, longest first, would match.
"""

import re

import pytest

import parsedatetime as pdt
from parsedatetime import _re_alternation

WORDS = [
    "twenty",
    "twenty one",
    "twenty-one",
    "two",
    "ten",
    "tan",
    "a",
    "half a",
    "half",
]


def longest_first(words):
    return "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))


@pytest.mark.parametrize(
    "text",
    [
        "twenty one",
        "twenty-one",
        "twenty",
        "twenty tw",
        "two",
        "ten",
        "tan",
        "a",
        "half a",
        "half an",
        "half",
        "x",
        "",
        "twenty-",
        "TWENTY ONE",
    ],
)
@pytest.mark.parametrize(
    "template", [r"(?:%s)", r"(?:%s)\b", r"\b(?:%s)\b", r"(?:%s)\s+"]
)
def test_matches_the_same_as_a_longest_first_alternation(text, template):
    old = re.compile(template % longest_first(WORDS), re.IGNORECASE)
    new = re.compile(template % _re_alternation(WORDS), re.IGNORECASE)
    for search in ("match", "search"):
        a, b = getattr(old, search)(text), getattr(new, search)(text)
        assert (a and a.span()) == (b and b.span())


def test_compound_numbers_are_not_listed_one_by_one():
    pattern = pdt.Constants("en_US", usePyICU=False).locale.re_values["numbers"]
    assert len(pattern) < 1000
