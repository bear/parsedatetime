from datetime import datetime

from parsedatetime import Calendar


def test_ago_applies_to_a_compound_duration():
    reference = datetime(2021, 8, 12, 12)
    result, _ = Calendar().parseDT("11 hours 0 min ago", sourceTime=reference)
    assert result == datetime(2021, 8, 12, 1)
