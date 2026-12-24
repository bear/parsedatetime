from datetime import datetime

import pytest

import parsedatetime as pdt

SOURCE = datetime(2026, 12, 23, 10, 20, 30)


@pytest.mark.parametrize('phrase, expected', [
    ('end of next month', datetime(2027, 1, 31, 9)),
    ('end of last month', datetime(2026, 11, 30, 9)),
    ('end of this month', datetime(2026, 12, 31, 9)),
    ('end of next month at 5pm', datetime(2027, 1, 31, 17)),
    ('end of march', datetime(2027, 3, 31, 10, 20, 30)),
    ('end of december', datetime(2026, 12, 31, 10, 20, 30)),
    ('end of Dec', datetime(2026, 12, 31, 10, 20, 30)),
    ('end of feb 2028', datetime(2028, 2, 29, 10, 20, 30)),
    ('end of next year', datetime(2027, 12, 31, 9)),
    ('end of last year', datetime(2025, 12, 31, 9)),
    ('end of march 5', datetime(2027, 3, 5, 10, 20, 30)),
])
def test_end_of_month_and_year(phrase, expected):
    result, context = pdt.Calendar().parseDT(phrase, SOURCE)

    assert result == expected
    assert context.hasDate
