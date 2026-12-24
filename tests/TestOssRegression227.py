from datetime import datetime

import parsedatetime as pdt


def test_past_five_years():
    cal = pdt.Calendar(pdt.Constants('en_US', usePyICU=False))
    reference = datetime(2026, 12, 23, 10)

    result, _ = cal.parseDT('past 5 years', reference)

    assert result == datetime(2021, 12, 23, 9)
