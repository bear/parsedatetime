# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test parsing of simple date and times
"""

import datetime
import unittest

import parsedatetime as pdt

from . import utils


class test(unittest.TestCase):
    @utils.assertEqualWithComparator
    def assertExpectedResult(self, result, check, **kwargs):
        return utils.compareResultByTimeTupleRangesAndFlags(result, check, **kwargs)

    def setUp(self):
        self.cal = pdt.Calendar()
        (
            self.yr,
            self.mth,
            self.dy,
            self.hr,
            self.mn,
            self.sec,
            self.wd,
            self.yd,
            self.isdst,
        ) = utils.FIXED_NOW.timetuple()

    def testTimes(self):
        start = datetime.datetime(
            self.yr, self.mth, self.dy, self.hr, self.mn, self.sec
        ).timetuple()

        targetStart = datetime.datetime(
            self.yr, self.mth, self.dy, 14, 0, 0
        ).timetuple()
        targetEnd = datetime.datetime(self.yr, self.mth, self.dy, 17, 30, 0).timetuple()

        self.assertExpectedResult(
            self.cal.evalRanges("2 pm - 5:30 pm", start), (targetStart, targetEnd, 2)
        )
        self.assertExpectedResult(
            self.cal.evalRanges("2pm - 5:30pm", start), (targetStart, targetEnd, 2)
        )
        self.assertExpectedResult(
            self.cal.evalRanges("2:00:00 pm - 5:30:00 pm", start),
            (targetStart, targetEnd, 2),
        )
        self.assertExpectedResult(
            self.cal.evalRanges("2 - 5:30pm", start), (targetStart, targetEnd, 2)
        )
        self.assertExpectedResult(
            self.cal.evalRanges("14:00 - 17:30", start), (targetStart, targetEnd, 2)
        )

        targetStart = datetime.datetime(
            self.yr, self.mth, self.dy, 10, 0, 0
        ).timetuple()
        targetEnd = datetime.datetime(self.yr, self.mth, self.dy, 13, 30, 0).timetuple()

        self.assertExpectedResult(
            self.cal.evalRanges("10AM - 1:30PM", start), (targetStart, targetEnd, 2)
        )
        self.assertExpectedResult(
            self.cal.evalRanges("10:00:00 am - 1:30:00 pm", start),
            (targetStart, targetEnd, 2),
        )
        self.assertExpectedResult(
            self.cal.evalRanges("10:00 - 13:30", start), (targetStart, targetEnd, 2)
        )

        targetStart = datetime.datetime(
            self.yr, self.mth, self.dy, 15, 30, 0
        ).timetuple()
        targetEnd = datetime.datetime(self.yr, self.mth, self.dy, 17, 0, 0).timetuple()

        self.assertExpectedResult(
            self.cal.evalRanges("today 3:30-5PM", start), (targetStart, targetEnd, 2)
        )

    def testDates(self):
        start = datetime.datetime(
            self.yr, self.mth, self.dy, self.hr, self.mn, self.sec
        ).timetuple()

        targetStart = datetime.datetime(
            2006, 8, 29, self.hr, self.mn, self.sec
        ).timetuple()
        targetEnd = datetime.datetime(
            2006, 9, 2, self.hr, self.mn, self.sec
        ).timetuple()

        self.assertExpectedResult(
            self.cal.evalRanges("August 29, 2006 - September 2, 2006", start),
            (targetStart, targetEnd, 1),
        )
        self.assertExpectedResult(
            self.cal.evalRanges("August 29 - September 2, 2006", start),
            (targetStart, targetEnd, 1),
        )

        targetStart = datetime.datetime(
            2006, 8, 29, self.hr, self.mn, self.sec
        ).timetuple()
        targetEnd = datetime.datetime(
            2006, 9, 2, self.hr, self.mn, self.sec
        ).timetuple()

        self.assertExpectedResult(
            self.cal.evalRanges("08/29/06 - 09/02/06", start),
            (targetStart, targetEnd, 1),
        )

    def testAbbreviatedAndDayFirstRanges(self):
        start = datetime.datetime(2026, 12, 23, 9).timetuple()
        first = datetime.datetime(2026, 12, 25, 9).timetuple()
        last = datetime.datetime(2026, 12, 31, 9).timetuple()
        for text in (
            "December 25 - December 31",
            "December 25-31",
            "Dec 25 - Dec 31",
            "Dec 25-31",
            "25 - 31 Dec",
            "25 - 31 December",
            "25 December - 31 December",
            "25 Dec - 31 December",
            "Dec 25 - 31 Dec",
            "25th - 31st Dec, 2026",
            "25 - 31 Dec 2026",
            "25 December 2026 - 31 December 2026",
        ):
            with self.subTest(text=text):
                self.assertExpectedResult(
                    self.cal.evalRanges(text, start), (first, last, 1)
                )

    def testDayFirstRangeAcrossNewYear(self):
        start = datetime.datetime(2026, 12, 23, 9).timetuple()
        first = datetime.datetime(2026, 12, 25, 9).timetuple()
        last = datetime.datetime(2027, 1, 2, 9).timetuple()
        for text in ("25 December - 2 Jan", "25 December 2026 - 2 Jan 2027"):
            with self.subTest(text=text):
                self.assertExpectedResult(
                    self.cal.evalRanges(text, start), (first, last, 1)
                )

    def testDayFirstRangeKeepsTimeFromRemainder(self):
        start = datetime.datetime(2026, 12, 23, 9).timetuple()
        first = datetime.datetime(2027, 12, 25, 10).timetuple()
        last = datetime.datetime(2027, 12, 31, 10).timetuple()
        self.assertExpectedResult(
            self.cal.evalRanges("25 - 31 Dec 2027 at 10am", start), (first, last, 1)
        )

    def testDayFirstRangeRequiresWholeDayAndMonth(self):
        start = datetime.datetime(2026, 12, 23, 9).timetuple()
        for text in ("125 - 31 Dec", "25 - 32 Dec", "25 - 31 Decemberish"):
            with self.subTest(text=text):
                self.assertExpectedResult(
                    self.cal.evalRanges(text, start), (start, start, 0)
                )

    def testDayFirstRangeUsesLocaleMonthNames(self):
        cal = pdt.Calendar(pdt.Constants(localeID="de_DE"))
        start = datetime.datetime(2026, 12, 23, 9).timetuple()
        first = datetime.datetime(2026, 12, 25, 9).timetuple()
        last = datetime.datetime(2026, 12, 31, 9).timetuple()
        self.assertExpectedResult(
            cal.evalRanges("25 - 31 Dez", start), (first, last, 1)
        )

    def _testSubRanges(self):
        start = datetime.datetime(
            self.yr, self.mth, self.dy, self.hr, self.mn, self.sec
        ).timetuple()

        targetStart = datetime.datetime(2006, 8, 1, 9, 0, 0).timetuple()
        targetEnd = datetime.datetime(2006, 8, 15, 9, 0, 0).timetuple()

        self.assertExpectedResult(
            self.cal.evalRanges("August 1-15, 2006", start), (targetStart, targetEnd, 1)
        )


if __name__ == "__main__":
    unittest.main()
