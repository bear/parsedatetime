# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test durations whose quantities are written without a space, like "1h30m"
"""

from datetime import datetime, timedelta

import pytest

from parsedatetime import Calendar, Constants

REFERENCE = datetime(2026, 12, 23, 12)


@pytest.mark.parametrize(
    "text, delta",
    [
        ("1h30m", timedelta(hours=1, minutes=30)),
        ("1h30min", timedelta(hours=1, minutes=30)),
        ("1h30m15s", timedelta(hours=1, minutes=30, seconds=15)),
        ("1w2d", timedelta(weeks=1, days=2)),
        ("2d4h", timedelta(days=2, hours=4)),
        ("1.5h30m", timedelta(hours=2)),
    ],
)
def test_joined_quantities(text, delta):
    cal = Calendar()
    for template, expected in (
        ("{}", REFERENCE + delta),
        ("in {}", REFERENCE + delta),
        ("{} from now", REFERENCE + delta),
        ("{} ago", REFERENCE - delta),
    ):
        result, _ = cal.parseDT(template.format(text), sourceTime=REFERENCE)
        assert result == expected, template


@pytest.mark.parametrize(
    "locale, text, delta",
    [
        ("de_DE", "30min", timedelta(minutes=30)),
        ("de_DE", "in 2h", timedelta(hours=2)),
        ("de_DE", "3Tage", timedelta(days=3)),
        ("nl_NL", "30min", timedelta(minutes=30)),
        ("nl_NL", "15min geleden", timedelta(minutes=-15)),
    ],
)
def test_locale_without_a_day_suffix(locale, text, delta):
    cal = Calendar(Constants(locale, usePyICU=False))
    result, _ = cal.parseDT(text, sourceTime=REFERENCE)
    assert result == REFERENCE + delta
    (match,) = cal.nlp(text, sourceTime=REFERENCE)
    assert (match[0], match[4]) == (REFERENCE + delta, text)


@pytest.mark.parametrize("text", ["a1h30m", "v2d4", "1h30x", "1h30m15x", "3d4f5d"])
def test_other_codes_are_not_durations(text):
    result, context = Calendar().parseDT(text, sourceTime=REFERENCE)
    assert result == REFERENCE
    assert not context.hasDateOrTime


def test_nlp_finds_joined_quantities():
    (match,) = Calendar().nlp("meet me in 1h30m please", sourceTime=REFERENCE)
    assert match[0] == datetime(2026, 12, 23, 13, 30)
    assert match[4] == "in 1h30m"
