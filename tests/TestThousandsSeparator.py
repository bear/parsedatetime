# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime, timedelta

import pytest

from parsedatetime import Calendar, Constants

REFERENCE = datetime(2026, 12, 29, 10)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("in 1,000 days", REFERENCE + timedelta(days=1000)),
        ("1,000 days ago", REFERENCE - timedelta(days=1000)),
        ("in 12,345 minutes", REFERENCE + timedelta(minutes=12345)),
        ("in 1,000.5 hours", REFERENCE + timedelta(hours=1000.5)),
        # a comma that is not a thousands separator keeps its old reading
        ("1 hour, 30 minutes ago", REFERENCE - timedelta(minutes=90)),
    ],
)
def test_thousands_separator_in_a_quantity(text, expected):
    result, _ = Calendar().parseDT(text, REFERENCE)
    assert result == expected


def test_thousands_separator_with_a_decimal_comma_locale():
    calendar = Calendar(Constants(localeID="de_DE", usePyICU=False))
    result, _ = calendar.parseDT("vor 1.000 Tagen", REFERENCE)
    assert result == REFERENCE - timedelta(days=1000)
    # the decimal comma itself still reads as a fraction
    result, _ = calendar.parseDT("vor 1,5 Stunden", REFERENCE)
    assert result == REFERENCE - timedelta(minutes=90)
