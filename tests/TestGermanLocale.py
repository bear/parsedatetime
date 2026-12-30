# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test parsing of simple date and times using the German locale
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

    def setUp(self):
        self.ptc = pdt.Constants("de_DE", usePyICU=False)
        self.cal = pdt.Calendar(self.ptc)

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

        if self.ptc.localeID != "de_DE":
            raise unittest.SkipTest(
                "Locale not set to de_DE - check if PyICU is installed"
            )

    def testVorDuration(self):
        start = datetime.datetime(2026, 12, 23, 10, 15)
        for phrase, expected in [
            ("vor 4 Stunden", datetime.datetime(2026, 12, 23, 6, 15)),
            ("vor 2 Tagen", datetime.datetime(2026, 12, 21, 10, 15)),
            ("vor einer Woche", datetime.datetime(2026, 12, 16, 10, 15)),
            ("vor einem Monat", datetime.datetime(2026, 11, 23, 10, 15)),
            ("vor 4 Stunden und 20 Minuten", datetime.datetime(2026, 12, 23, 5, 55)),
            ("in 4 Stunden", datetime.datetime(2026, 12, 23, 14, 15)),
        ]:
            with self.subTest(phrase=phrase):
                result, _ = self.cal.parseDT(phrase, start)
                self.assertEqual(result, expected)

    def testVorBeforeDateOrTime(self):
        # a Wednesday
        start = datetime.datetime(2026, 12, 23, 10, 15)
        for phrase, expected in [
            ("2 Tage vor Samstag", datetime.datetime(2026, 12, 24, 9)),
            ("2 Tage vor nächsten Freitag", datetime.datetime(2026, 12, 30, 9)),
            ("2 Tage vor morgen", datetime.datetime(2026, 12, 22, 9)),
            ("2 Tage vor dem 5. Mai", datetime.datetime(2027, 5, 3, 10, 15)),
            ("1 Woche vor Mai", datetime.datetime(2027, 4, 24, 10, 15)),
            ("30 Minuten vor 17:00", datetime.datetime(2026, 12, 23, 16, 30)),
            ("1 Tag und 2 Stunden vor Samstag", datetime.datetime(2026, 12, 25, 7)),
            # no duration before it, or no date or time after it
            ("vor Samstag", datetime.datetime(2026, 12, 26, 10, 15)),
            ("10 Minuten vor Ort", datetime.datetime(2026, 12, 23, 10, 25)),
            ("2 Stunden vor Ort am Samstag", datetime.datetime(2026, 12, 26, 12, 15)),
            ("Samstag vor 2 Wochen", datetime.datetime(2026, 12, 9, 10, 15)),
        ]:
            with self.subTest(phrase=phrase):
                result, _ = self.cal.parseDT(phrase, start)
                self.assertEqual(result, expected)

    def testHourAfterUm(self):
        start = datetime.datetime(2026, 12, 23, 10, 15)
        for phrase, expected in [
            ("gestern um 5", datetime.datetime(2026, 12, 22, 5)),
            ("gestern um 17", datetime.datetime(2026, 12, 22, 17)),
            ("um 0 Uhr", datetime.datetime(2026, 12, 23, 0)),
            ("um 17:30", datetime.datetime(2026, 12, 23, 17, 30)),
            ("um 5 Stunden", datetime.datetime(2026, 12, 23, 15, 15)),
        ]:
            with self.subTest(phrase=phrase):
                result, _ = self.cal.parseDT(phrase, start)
                self.assertEqual(result, expected)

    def testTimes(self):
        start = datetime.datetime(
            self.yr, self.mth, self.dy, self.hr, self.mn, self.sec
        ).timetuple()
        target = datetime.datetime(self.yr, self.mth, self.dy, 23, 0, 0).timetuple()

        self.assertExpectedResult(
            self.cal.parse("23:00:00", start),
            (
                target,
                pdtContext(
                    pdtContext.ACU_HOUR | pdtContext.ACU_MIN | pdtContext.ACU_SEC
                ),
            ),
        )
        self.assertExpectedResult(
            self.cal.parse("23:00", start),
            (target, pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN)),
        )
        self.assertExpectedResult(
            self.cal.parse("2300", start),
            (target, pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN)),
        )

        target = datetime.datetime(self.yr, self.mth, self.dy, 11, 0, 0).timetuple()

        self.assertExpectedResult(
            self.cal.parse("11:00:00", start),
            (
                target,
                pdtContext(
                    pdtContext.ACU_HOUR | pdtContext.ACU_MIN | pdtContext.ACU_SEC
                ),
            ),
        )
        self.assertExpectedResult(
            self.cal.parse("11:00", start),
            (target, pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN)),
        )
        self.assertExpectedResult(
            self.cal.parse("1100", start),
            (target, pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN)),
        )

        target = datetime.datetime(self.yr, self.mth, self.dy, 7, 30, 0).timetuple()

        self.assertExpectedResult(
            self.cal.parse("730", start),
            (target, pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN)),
        )
        self.assertExpectedResult(
            self.cal.parse("0730", start),
            (target, pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN)),
        )

        target = datetime.datetime(self.yr, self.mth, self.dy, 17, 30, 0).timetuple()

        self.assertExpectedResult(
            self.cal.parse("1730", start),
            (target, pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN)),
        )
        self.assertExpectedResult(
            self.cal.parse("173000", start),
            (
                target,
                pdtContext(
                    pdtContext.ACU_HOUR | pdtContext.ACU_MIN | pdtContext.ACU_SEC
                ),
            ),
        )

    def testDates(self):
        start = datetime.datetime(
            self.yr, self.mth, self.dy, self.hr, self.mn, self.sec
        ).timetuple()
        target = datetime.datetime(2006, 8, 25, self.hr, self.mn, self.sec).timetuple()

        self.assertExpectedResult(
            self.cal.parse("25.08.2006", start),
            (
                target,
                pdtContext(
                    pdtContext.ACU_YEAR | pdtContext.ACU_MONTH | pdtContext.ACU_DAY
                ),
            ),
        )
        self.assertExpectedResult(
            self.cal.parse("25.8.06", start),
            (
                target,
                pdtContext(
                    pdtContext.ACU_YEAR | pdtContext.ACU_MONTH | pdtContext.ACU_DAY
                ),
            ),
        )

        if self.mth > 8 or (self.mth == 8 and self.dy > 25):
            target = datetime.datetime(
                self.yr + 1, 8, 25, self.hr, self.mn, self.sec
            ).timetuple()
        else:
            target = datetime.datetime(
                self.yr, 8, 25, self.hr, self.mn, self.sec
            ).timetuple()

        self.assertExpectedResult(
            self.cal.parse("25.8", start),
            (target, pdtContext(pdtContext.ACU_MONTH | pdtContext.ACU_DAY)),
        )
        self.assertExpectedResult(
            self.cal.parse("25.08", start),
            (target, pdtContext(pdtContext.ACU_MONTH | pdtContext.ACU_DAY)),
        )

    def testInflectedModifiers(self):
        start = datetime.datetime(2026, 6, 15, 12, 0, 0)  # Monday
        self.assertExpectedResult(
            self.cal.parse("letzten freitag", start),
            (
                datetime.datetime(2026, 6, 12, 9, 0, 0).timetuple(),
                pdtContext(pdtContext.ACU_DAY),
            ),
        )
        self.assertExpectedResult(
            self.cal.parse("nächsten freitag", start),
            (
                datetime.datetime(2026, 6, 26, 9, 0, 0).timetuple(),
                pdtContext(pdtContext.ACU_DAY),
            ),
        )
        self.assertExpectedResult(
            self.cal.parse("diesen freitag", start),
            (
                datetime.datetime(2026, 6, 19, 9, 0, 0).timetuple(),
                pdtContext(pdtContext.ACU_DAY),
            ),
        )
        self.assertExpectedResult(
            self.cal.parse("nächste woche", start),
            (
                datetime.datetime(2026, 6, 22, 9, 0, 0).timetuple(),
                pdtContext(pdtContext.ACU_WEEK),
            ),
        )
        self.assertExpectedResult(
            self.cal.parse("letzte woche", start),
            (
                datetime.datetime(2026, 6, 8, 9, 0, 0).timetuple(),
                pdtContext(pdtContext.ACU_WEEK),
            ),
        )
        self.assertExpectedResult(
            self.cal.parse("letztes jahr", start),
            (
                datetime.datetime(2025, 1, 1, 9, 0, 0).timetuple(),
                pdtContext(pdtContext.ACU_YEAR),
            ),
        )
        self.assertExpectedResult(
            self.cal.parse("nächstes jahr", start),
            (
                datetime.datetime(2027, 1, 1, 9, 0, 0).timetuple(),
                pdtContext(pdtContext.ACU_YEAR),
            ),
        )


if __name__ == "__main__":
    unittest.main()
