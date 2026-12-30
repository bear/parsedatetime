# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test parsing of simple date and times using the French locale

Note: requires PyICU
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
        locale = "fr_FR"
        self.ptc = pdt.Constants(locale, usePyICU=False)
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

        if self.ptc.localeID != locale:
            raise unittest.SkipTest(
                "Locale not set to fr_FR - check if PyICU is installed"
            )

    def testTodayApostrophes(self):
        source = datetime.datetime(2026, 12, 23, 12)
        for text in ("aujourd'hui", "aujourd’hui"):
            with self.subTest(text=text):
                result, status = self.cal.parseDT(text, source)
                self.assertTrue(status.hasDate)
                self.assertEqual(result.date(), source.date())
                matches = self.cal.nlp(f"Pour {text}.", source)
                self.assertEqual([m[4] for m in matches], [text])

    def testClockHours(self):
        start = datetime.datetime(2026, 12, 23, 9, 0, 0).timetuple()

        for phrase, expected in (
            ("10h", (2026, 12, 23, 10)),
            ("à 10h", (2026, 12, 23, 10)),
            ("À 15H", (2026, 12, 23, 15)),
            ("10 h", (2026, 12, 23, 10)),
            ("10h du matin", (2026, 12, 23, 10)),
            ("demain à 10h", (2026, 12, 24, 10)),
            ("17 mars à 10h", (2027, 3, 17, 10)),
        ):
            result, _ = self.cal.parse(phrase, start)
            self.assertEqual(result[:4], expected, phrase)

    def testHourDurations(self):
        start = datetime.datetime(2026, 12, 23, 9, 0, 0).timetuple()

        for phrase, expected in (
            ("dans 3h", (2026, 12, 23, 12, 0)),
            ("dans environ 3h", (2026, 12, 23, 12, 0)),
            ("dans les 2h", (2026, 12, 23, 11, 0)),
            ("+2h", (2026, 12, 23, 11, 0)),
            ("2h 30min", (2026, 12, 23, 11, 30)),
            ("dans 1j et 2h", (2026, 12, 24, 11, 0)),
            ("24h", (2026, 12, 24, 9, 0)),
        ):
            result, _ = self.cal.parse(phrase, start)
            self.assertEqual(result[:5], expected, phrase)

    def testLaterHoursOfADuration(self):
        start = datetime.datetime(2026, 12, 23, 9, 0, 0).timetuple()

        for phrase in (
            "dans 1h et 2h",
            "dans 1h, 2h",
            "dans 1h puis 2h",
            "dans 2 heures et 3h",
            "3h de plus",
        ):
            result, _ = self.cal.parse(phrase, start)
            hour = 14 if phrase == "dans 2 heures et 3h" else 12
            self.assertEqual(result[:5], (2026, 12, 23, hour, 0), phrase)

    def testLaterHoursOfAClockTime(self):
        for phrase, expected in (
            ("10h et 12h", "10h00 et 12h00"),
            ("à 10h, 14h", "à 10h00, 14h00"),
        ):
            self.assertEqual(self.cal._clockHoursAsTimes(phrase), expected)

    def testDurationsNotReadAsTimes(self):
        for phrase in (
            "il y a 2h",
            "il y a 1j 2h",
            "depuis 2h",
            "2h plus tard",
            "3h avant",
            "1h et 2h plus tard",
            "1h et puis 2h de plus",
        ):
            self.assertEqual(self.cal._clockHoursAsTimes(phrase), phrase)

    def testSpacedRange(self):
        self.assertEqual(self.cal._clockHoursAsTimes("10h - 12h"), "10h00 - 12h00")

    def testRangeOfHours(self):
        start = datetime.datetime(2026, 12, 23, 9).timetuple()
        for phrase, first, last in (
            ("17h - 18h", (23, 17, 0), (23, 18, 0)),
            ("17h-18h", (23, 17, 0), (23, 18, 0)),
            ("17H - 18H", (23, 17, 0), (23, 18, 0)),
            ("17h - 18h30", (23, 17, 0), (23, 18, 30)),
            ("17h30 - 18h", (23, 17, 30), (23, 18, 0)),
            ("demain 9h - 12h", (24, 9, 0), (24, 12, 0)),
            ("lundi 9h - 12h", (28, 9, 0), (28, 12, 0)),
            ("22h - 2h", (23, 22, 0), (24, 2, 0)),
        ):
            with self.subTest(phrase=phrase):
                startDT, endDT, flag = self.cal.evalRanges(phrase, start)
                self.assertEqual((startDT[2:5], endDT[2:5], flag), (first, last, 2))

        # lengths of time are not times of day
        for phrase in ("dans 2h - 3h", "il y a 2h - 3h", "2h - 3h plus tard"):
            with self.subTest(phrase=phrase):
                self.assertEqual(self.cal.evalRanges(phrase, start)[2], 0)

    def testTimes(self):
        start = datetime.datetime(
            self.yr, self.mth, self.dy, self.hr, self.mn, self.sec
        ).timetuple()
        target = datetime.datetime(self.yr, self.mth, self.dy, 23, 0, 0).timetuple()

        self.assertExpectedResult(
            self.cal.parse("2300", start),
            (target, pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN)),
        )
        self.assertExpectedResult(
            self.cal.parse("23:00", start),
            (target, pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN)),
        )

        target = datetime.datetime(self.yr, self.mth, self.dy, 11, 0, 0).timetuple()

        self.assertExpectedResult(
            self.cal.parse("1100", start),
            (target, pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN)),
        )
        self.assertExpectedResult(
            self.cal.parse("11:00", start),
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
            self.cal.parse("25/08/2006", start),
            (
                target,
                pdtContext(
                    pdtContext.ACU_YEAR | pdtContext.ACU_MONTH | pdtContext.ACU_DAY
                ),
            ),
        )
        self.assertExpectedResult(
            self.cal.parse("25/8/06", start),
            (
                target,
                pdtContext(
                    pdtContext.ACU_YEAR | pdtContext.ACU_MONTH | pdtContext.ACU_DAY
                ),
            ),
        )
        self.assertExpectedResult(
            self.cal.parse("août 25, 2006", start),
            (
                target,
                pdtContext(
                    pdtContext.ACU_YEAR | pdtContext.ACU_MONTH | pdtContext.ACU_DAY
                ),
            ),
        )
        self.assertExpectedResult(
            self.cal.parse("août 25 2006", start),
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
            self.cal.parse("25/8", start),
            (target, pdtContext(pdtContext.ACU_MONTH | pdtContext.ACU_DAY)),
        )
        self.assertExpectedResult(
            self.cal.parse("25/08", start),
            (target, pdtContext(pdtContext.ACU_MONTH | pdtContext.ACU_DAY)),
        )

    def testWeekdayBeforeNamedDate(self):
        text = "jeudi 17 février 2011"
        start = datetime.datetime(2020, 1, 1)
        expected = datetime.datetime(2011, 2, 17)

        self.assertEqual(self.cal.parseDT(text, sourceTime=start)[0], expected)
        self.assertEqual(self.cal.nlp(text, sourceTime=start)[0][0], expected)

    def testWeekDays(self):
        start = datetime.datetime(
            self.yr, self.mth, self.dy, self.hr, self.mn, self.sec
        ).timetuple()

        o1 = self.ptc.CurrentDOWParseStyle
        o2 = self.ptc.DOWParseStyle

        # set it up so the current dow returns current day
        self.ptc.CurrentDOWParseStyle = True
        self.ptc.DOWParseStyle = 1

        for i in range(0, 7):
            dow = self.ptc.shortWeekdays[i]
            print(dow)

            result = self.cal.parse(dow, start)

            yr, mth, dy, hr, mn, sec, wd, yd, isdst = result[0]

            self.assertEqual(wd, i)

        self.ptc.CurrentDOWParseStyle = o1
        self.ptc.DOWParseStyle = o2


if __name__ == "__main__":
    unittest.main()
