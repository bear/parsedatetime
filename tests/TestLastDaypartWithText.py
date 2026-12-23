from datetime import date, datetime

import parsedatetime as pdt


def test_last_night_with_trailing_text():
    calendar = pdt.Calendar(constants=pdt.Constants(localeID='en_US'))
    result, _ = calendar.parseDT('last night at the concert',
                                 sourceTime=date(2016, 4, 13))

    assert result == datetime(2016, 4, 12, 21, 0)
