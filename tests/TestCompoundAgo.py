from datetime import datetime

from parsedatetime import Calendar


def test_ago_applies_to_a_compound_duration():
    reference = datetime(2021, 8, 12, 12)
    result, _ = Calendar().parseDT("11 hours 0 min ago", sourceTime=reference)
    assert result == datetime(2021, 8, 12, 1)


def test_before_applies_to_the_whole_duration_across_a_year_boundary():
    reference = datetime(2026, 1, 2, 1)
    result, _ = Calendar().parseDT("3 days 2 hours before now", sourceTime=reference)
    assert result == datetime(2025, 12, 29, 23)
