# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test Calendar.Inc() routine
"""

import datetime
import unittest
from unittest.mock import patch

import parsedatetime as pdt

from . import utils


class test(unittest.TestCase):
    @utils.assertEqualWithComparator
    def assertExpectedResult(self, result, check, **kwargs):
        return utils.compareResultByTimeTuplesAndFlags(
            (result, 1), (check, 1), **kwargs
        )

    def setUp(self):
        self.cal = pdt.Calendar()

    def testIncStructTime(self):
        source = datetime.datetime(2024, 1, 31, 8, 10, 15).timetuple()
        self.assertEqual(
            self.cal.inc(source, month=1), datetime.datetime(2024, 2, 29, 8, 10, 15)
        )

    def testIncUsesLocalTime(self):
        now = datetime.datetime(2024, 2, 29, 8, 10, 15).timetuple()
        with patch("parsedatetime.time.localtime", return_value=now):
            self.assertEqual(
                self.cal.inc(year=1), datetime.datetime(2025, 2, 28, 8, 10, 15)
            )
            self.assertEqual(self.cal.inc(None), datetime.datetime(*now[:6]))

    def testIncPreservesFoldWithoutAnOffset(self):
        # The second 01:30 on a clock change day compares equal to the first.
        source = datetime.datetime(2024, 11, 3, 1, 30, fold=1)
        for offset in ({}, {"month": 0}, {"month": 12, "year": -1}):
            with self.subTest(offset=offset):
                result = self.cal.inc(source, **offset)
                self.assertEqual(result, source)
                self.assertEqual(result.fold, source.fold)

    def testIncMonths(self):
        s = datetime.datetime(2006, 1, 1, 12, 0, 0)
        t = datetime.datetime(2006, 2, 1, 12, 0, 0)
        self.assertExpectedResult(self.cal.inc(s, month=1).timetuple(), t.timetuple())

        s = datetime.datetime(2006, 12, 1, 12, 0, 0)
        t = datetime.datetime(2007, 1, 1, 12, 0, 0)
        self.assertExpectedResult(self.cal.inc(s, month=1).timetuple(), t.timetuple())

        # leap year, Feb 1
        s = datetime.datetime(2008, 2, 1, 12, 0, 0)
        t = datetime.datetime(2008, 3, 1, 12, 0, 0)
        self.assertExpectedResult(self.cal.inc(s, month=1).timetuple(), t.timetuple())

        # leap year, Feb 29
        s = datetime.datetime(2008, 2, 29, 12, 0, 0)
        t = datetime.datetime(2008, 3, 29, 12, 0, 0)
        self.assertExpectedResult(self.cal.inc(s, month=1).timetuple(), t.timetuple())

        s = datetime.datetime(2006, 1, 1, 12, 0, 0)
        t = datetime.datetime(2005, 12, 1, 12, 0, 0)
        self.assertExpectedResult(self.cal.inc(s, month=-1).timetuple(), t.timetuple())

        # End of month Jan 31 to Feb - February only has 28 days
        s = datetime.datetime(2006, 1, 31, 12, 0, 0)
        t = datetime.datetime(2006, 2, 28, 12, 0, 0)
        self.assertExpectedResult(self.cal.inc(s, month=1).timetuple(), t.timetuple())

        # walk thru months and make sure month increment doesn't set the day
        # to be past the last day of the new month
        # think Jan transition to Feb - 31 days to 28 days
        for m in range(1, 11):
            d = self.cal.ptc.daysInMonth(m, 2006)
            s = datetime.datetime(2006, m, d, 12, 0, 0)

            if d > self.cal.ptc.daysInMonth(m + 1, 2006):
                d = self.cal.ptc.daysInMonth(m + 1, 2006)

            t = datetime.datetime(2006, m + 1, d, 12, 0, 0)

            self.assertExpectedResult(
                self.cal.inc(s, month=1).timetuple(), t.timetuple()
            )

    def testIncYears(self):
        s = datetime.datetime(2006, 1, 1, 12, 0, 0)
        t = datetime.datetime(2007, 1, 1, 12, 0, 0)
        self.assertExpectedResult(self.cal.inc(s, year=1).timetuple(), t.timetuple())

        s = datetime.datetime(2006, 1, 1, 12, 0, 0)
        t = datetime.datetime(2008, 1, 1, 12, 0, 0)
        self.assertExpectedResult(self.cal.inc(s, year=2).timetuple(), t.timetuple())

        s = datetime.datetime(2006, 12, 31, 12, 0, 0)
        t = datetime.datetime(2007, 12, 31, 12, 0, 0)
        self.assertExpectedResult(self.cal.inc(s, year=1).timetuple(), t.timetuple())

        s = datetime.datetime(2006, 12, 31, 12, 0, 0)
        t = datetime.datetime(2005, 12, 31, 12, 0, 0)
        self.assertExpectedResult(self.cal.inc(s, year=-1).timetuple(), t.timetuple())

        s = datetime.datetime(2008, 3, 1, 12, 0, 0)
        t = datetime.datetime(2009, 3, 1, 12, 0, 0)
        self.assertExpectedResult(self.cal.inc(s, year=1).timetuple(), t.timetuple())

        s = datetime.datetime(2008, 3, 1, 12, 0, 0)
        t = datetime.datetime(2007, 3, 1, 12, 0, 0)
        self.assertExpectedResult(self.cal.inc(s, year=-1).timetuple(), t.timetuple())


if __name__ == "__main__":
    unittest.main()
