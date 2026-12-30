# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test parsing of units
"""

import datetime
import unittest

import parsedatetime as pdt
from parsedatetime.context import pdtContext

from . import utils


class test(unittest.TestCase):
    @utils.assertEqualWithComparator
    def assertExpectedResult(self, result, check, **kwargs):
        return utils.compareResultByTimeTuplesAndFlags(result, check, **kwargs)

    @utils.assertEqualWithComparator
    def assertExpectedErrorFlag(self, result, check, **kwargs):
        return utils.compareResultByFlags(result, check, **kwargs)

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

    def testErrors(self):
        s = utils.FIXED_NOW
        start = s.timetuple()

        # These tests all return current date/time as they are out of range
        self.assertExpectedResult(self.cal.parse("01/0", start), (start, pdtContext()))
        self.assertExpectedResult(self.cal.parse("08/35", start), (start, pdtContext()))
        self.assertExpectedResult(self.cal.parse("18/35", start), (start, pdtContext()))
        self.assertExpectedResult(self.cal.parse("1799", start), (start, pdtContext()))
        self.assertExpectedResult(self.cal.parse("781", start), (start, pdtContext()))
        self.assertExpectedResult(self.cal.parse("2702", start), (start, pdtContext()))
        self.assertExpectedResult(self.cal.parse("78", start), (start, pdtContext()))
        self.assertExpectedResult(self.cal.parse("11", start), (start, pdtContext()))
        self.assertExpectedResult(self.cal.parse("1", start), (start, pdtContext()))
        self.assertExpectedResult(
            self.cal.parse("174565", start), (start, pdtContext())
        )
        self.assertExpectedResult(
            self.cal.parse("177505", start), (start, pdtContext())
        )
        # ensure short month names do not cause false positives within a word -
        # jun (june)
        self.assertExpectedResult(
            self.cal.parse("injunction", start), (start, pdtContext())
        )
        # ensure short month names do not cause false positives at the start of
        # a word - jul (juuly)
        self.assertExpectedResult(
            self.cal.parse("julius", start), (start, pdtContext())
        )
        # ensure short month names do not cause false positives at the end of a
        # word - mar (march)
        self.assertExpectedResult(self.cal.parse("lamar", start), (start, pdtContext()))
        # ensure short weekday names do not cause false positives within a word
        # - mon (monday)
        self.assertExpectedResult(
            self.cal.parse("demonize", start), (start, pdtContext())
        )
        # ensure short weekday names do not cause false positives at the start
        # of a word - mon (monday)
        self.assertExpectedResult(self.cal.parse("money", start), (start, pdtContext()))
        # ensure short weekday names do not cause false positives at the end of
        # a word - th (thursday)
        self.assertExpectedResult(self.cal.parse("month", start), (start, pdtContext()))
        self.assertExpectedErrorFlag(
            self.cal.parse("30/030/01/071/07", start), (start, pdtContext())
        )
        # overflow due to Python's datetime
        self.assertExpectedResult(
            self.cal.parse("12345 y", start), (start, pdtContext())
        )
        self.assertExpectedResult(
            self.cal.parse("654321 w", start), (start, pdtContext())
        )
        self.assertExpectedResult(
            self.cal.parse("3700000 d", start), (start, pdtContext())
        )
        for text in (
            "last 5000 years",
            "next 12345 years",
            "last 54321 months",
            "next 654321 weeks",
            "next 3700000 days",
        ):
            with self.subTest(text=text):
                self.assertExpectedResult(
                    self.cal.parse(text, start), (start, pdtContext())
                )

        # the rest of the text is still read
        self.assertExpectedResult(
            self.cal.parse("5pm last 5000 years", start),
            (s.replace(hour=17, minute=0).timetuple(), pdtContext(pdtContext.ACU_HOUR)),
        )
        matches = self.cal.nlp(
            "It grew over the last 5000 years. Meet me tomorrow at 5pm", start
        )
        self.assertEqual(matches[-1][0], datetime.datetime(2024, 6, 13, 17))
        self.assertEqual(matches[-1][4], "tomorrow at 5pm")

    def testPastTheEndOfTheCalendar(self):
        last = datetime.datetime(9999, 12, 31, 10, 30)
        for text in ("tomorrow", "friday", "monday", "5/6", "may 5", "jan 1"):
            with self.subTest(text=text):
                self.assertExpectedResult(
                    self.cal.parse(text, last.timetuple()),
                    (last.timetuple(), pdtContext()),
                )
                self.assertEqual(
                    self.cal.nlp(text, last),
                    ((last, pdtContext(), 0, len(text), text),),
                )

        # the date that was read stays
        start = datetime.datetime(2026, 12, 23, 10, 30)
        for text in ("12/31/9999 5/6", "12/31/9999 may 5", "12/31/9999 friday"):
            with self.subTest(text=text):
                self.assertEqual(self.cal.parseDT(text, start)[0], last)
        for text in ("tomorrow 12/31/9999", "12/31/9999 tomorrow"):
            with self.subTest(text=text):
                result = self.cal.parseDT(text, start)[0]
                self.assertEqual(result.date(), last.date())

    def testEndOfTheDayInTheFarFuture(self):
        start = datetime.datetime(2026, 12, 23, 10, 30)
        for text, check in (
            ("12/31/3500 24:00", datetime.datetime(3501, 1, 1)),
            ("24:00 may 9999", datetime.datetime(9999, 5, 2)),
            ("12/30/9999 24:00", datetime.datetime(9999, 12, 31)),
            ("12/31/9999 24:00", datetime.datetime(9999, 12, 31)),
        ):
            with self.subTest(text=text):
                self.assertEqual(self.cal.parseDT(text, start)[0], check)
                self.assertEqual(self.cal.nlp(text, start)[0][0], check)

        startDT, endDT, flag = self.cal.evalRanges(
            "12/31/3500 10pm - 2am", start.timetuple()
        )
        self.assertEqual(startDT[:5], (3500, 12, 31, 22, 0))
        self.assertEqual((endDT[:5], flag), ((3501, 1, 1, 2, 0), 2))

    def testInvalidDateText(self):
        start = datetime.datetime(2013, 6, 15, 12, 30).timetuple()
        for locale in ("en_US", "de_DE"):
            cal = pdt.Calendar(pdt.Constants(localeID=locale, usePyICU=False))
            for text in ("2013", "", "not a date"):
                for source in (None, start):
                    with self.subTest(locale=locale, text=text, source=source):
                        with self.assertRaisesRegex(ValueError, "month name"):
                            cal.parseDateText(text, source)

        self.assertEqual(
            self.cal.parseDateText("July 20, 2013", start)[:6], (2013, 7, 20, 12, 30, 0)
        )


if __name__ == "__main__":
    unittest.main()
