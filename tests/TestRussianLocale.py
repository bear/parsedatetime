# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test parsing of simple date and times using the Russian locale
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
        locale = "ru_RU"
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
                "Locale not set to %s - check if PyICU is installed" % locale
            )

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

    def testDatesLang(self):
        start = utils.FIXED_NOW.timetuple()
        target = datetime.datetime(2006, 8, 25, 23, 5).timetuple()
        self.assertExpectedResult(
            self.cal.parse("25 августа 2006 23:05", start),
            (
                target,
                pdtContext(
                    pdtContext.ACU_YEAR
                    | pdtContext.ACU_MONTH
                    | pdtContext.ACU_DAY
                    | pdtContext.ACU_HOUR
                    | pdtContext.ACU_MIN
                ),
            ),
        )
        target = datetime.datetime(2006, 8, 25, self.hr, self.mn, self.sec).timetuple()
        self.assertExpectedResult(
            self.cal.parse("25 августа 2006", start),
            (
                target,
                pdtContext(
                    pdtContext.ACU_YEAR | pdtContext.ACU_MONTH | pdtContext.ACU_DAY
                ),
            ),
        )

    def testConjugate(self):
        start = utils.FIXED_NOW.timetuple()
        target = datetime.datetime(2006, 9, 25, 23, 5).timetuple()
        self.assertExpectedResult(
            self.cal.parse("25 сентября 2006 23:05", start),
            (
                target,
                pdtContext(
                    pdtContext.ACU_YEAR
                    | pdtContext.ACU_MONTH
                    | pdtContext.ACU_DAY
                    | pdtContext.ACU_HOUR
                    | pdtContext.ACU_MIN
                ),
            ),
        )
        # self.assertExpectedResult(
        #     self.cal.parse('25 сентябрь 2006 23:05'), (target, pdtContext(pdtContext.ACU_YEAR | pdtContext.ACU_MONTH | pdtContext.ACU_DAY | pdtContext.ACU_HOUR | pdtContext.ACU_MIN)))

    def testdayOffsets(self):
        def get_datetime(tuple_time):
            return datetime.datetime(*tuple_time[:6]).date()

        start = utils.FIXED_NOW.timetuple()
        now = utils.FIXED_NOW.date()

        self.assertEqual(
            get_datetime(self.cal.parse("вчера", start)[0]),
            now - datetime.timedelta(days=1),
        )
        self.assertEqual(
            get_datetime(self.cal.parse("завтра", start)[0]),
            now + datetime.timedelta(days=1),
        )

        self.assertEqual(
            get_datetime(self.cal.parse("позавчера", start)[0]),
            now - datetime.timedelta(days=2),
        )

        self.assertEqual(
            get_datetime(self.cal.parse("послезавтра", start)[0]),
            now + datetime.timedelta(days=2),
        )


if __name__ == "__main__":
    unittest.main()
