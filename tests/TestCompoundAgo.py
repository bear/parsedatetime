from datetime import datetime

import pytest

from parsedatetime import Calendar


def test_ago_applies_to_a_compound_duration():
    reference = datetime(2021, 8, 12, 12)
    result, _ = Calendar().parseDT("11 hours 0 min ago", sourceTime=reference)
    assert result == datetime(2021, 8, 12, 1)


@pytest.mark.parametrize('text, expected', [
    ('3 days 2 hours before now', datetime(2026, 12, 20, 10)),
    ('1 day 5 hours before now', datetime(2026, 12, 22, 7)),
    ('3d 2h before now', datetime(2026, 12, 20, 10)),
    ('1 year 2 months 3 days before now', datetime(2025, 10, 20, 12)),
    ('1 hour 30 minutes before 5pm', datetime(2026, 12, 23, 15, 30)),
    ('2 days before now', datetime(2026, 12, 21, 12)),
    ('3 days 2 hours after now', datetime(2026, 12, 26, 14)),
])
def test_before_applies_to_a_compound_duration(text, expected):
    reference = datetime(2026, 12, 23, 12)
    result, _ = Calendar().parseDT(text, sourceTime=reference)
    assert result == expected


def test_before_applies_to_the_whole_duration_across_a_year_boundary():
    reference = datetime(2026, 1, 2, 1)
    result, _ = Calendar().parseDT("3 days 2 hours before now", sourceTime=reference)
    assert result == datetime(2025, 12, 29, 23)
