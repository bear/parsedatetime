from datetime import datetime

import parsedatetime as pdt


def test_first_day_of_this_month_at_midnight():
    result, _ = pdt.Calendar().parseDT(
        'the first day of this month at midnight', datetime(2025, 4, 21, 15, 30)
    )

    assert result == datetime(2025, 4, 1)
