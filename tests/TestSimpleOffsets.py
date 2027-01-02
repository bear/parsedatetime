# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test parsing of 'simple' offsets
"""

import calendar
import datetime
import unittest

import parsedatetime as pdt
from parsedatetime.context import pdtContext

from . import utils


def _truncateResult(result, trunc_seconds=True, trunc_hours=False):
    try:
        dt, flag = result
    except ValueError:
        # wtf?!
        return result
    if trunc_seconds:
        dt = dt[:5] + (0,) * 4
    if trunc_hours:
        dt = dt[:3] + (0,) * 6
    return dt, flag


_tr = _truncateResult


class test(unittest.TestCase):
    @utils.assertEqualWithComparator
    def assertExpectedResult(self, result, check, **kwargs):
        return utils.compareResultByTimeTuplesAndFlags(result, check, **kwargs)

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

    def testNow(self):
        s = utils.FIXED_NOW

        start = s.timetuple()
        target = s.timetuple()

        self.assertExpectedResult(
            self.cal.parse("now", start), (target, pdtContext(pdtContext.ACU_NOW))
        )

    def testRightNow(self):
        s = utils.FIXED_NOW

        start = s.timetuple()
        target = s.timetuple()

        self.assertExpectedResult(
            self.cal.parse("right now", start), (target, pdtContext(pdtContext.ACU_NOW))
        )

    def testOffsetFromDayOfWeek(self):
        self.cal.ptc.StartTimeFromSourceTime = True

        s = datetime.datetime(2016, 2, 16)  # a Tuesday
        t = datetime.datetime(2016, 2, 18)  # Thursday of the same week
        tPlusOffset = t + datetime.timedelta(hours=1)

        start = s.timetuple()
        target = t.timetuple()
        targetPlusOffset = tPlusOffset.timetuple()

        self.assertExpectedResult(
            self.cal.parse("Thursday", start), (target, pdtContext(pdtContext.ACU_DAY))
        )

        self.assertExpectedResult(
            self.cal.parse("one hour from Thursday", start),
            (targetPlusOffset, pdtContext(pdtContext.ACU_DAY | pdtContext.ACU_HOUR)),
        )

    def testOffsetBeforeDayOfWeek(self):
        self.cal.ptc.StartTimeFromSourceTime = True

        s = datetime.datetime(2016, 2, 16)  # a Tuesday
        t = datetime.datetime(2016, 2, 18)  # Thursday of the same week
        tPlusOffset = t + datetime.timedelta(hours=-1)

        start = s.timetuple()
        target = t.timetuple()
        targetPlusOffset = tPlusOffset.timetuple()

        self.assertExpectedResult(
            self.cal.parse("Thursday", start), (target, pdtContext(pdtContext.ACU_DAY))
        )

        self.assertExpectedResult(
            self.cal.parse("one hour before Thursday", start),
            (targetPlusOffset, pdtContext(pdtContext.ACU_DAY | pdtContext.ACU_HOUR)),
        )

    def testMinutesFromNow(self):
        s = utils.FIXED_NOW
        t = s + datetime.timedelta(minutes=5)

        start = s.timetuple()
        target = t.timetuple()

        self.assertExpectedResult(
            self.cal.parse("5 minutes from now", start),
            (target, pdtContext(pdtContext.ACU_MIN | pdtContext.ACU_NOW)),
        )
        self.assertExpectedResult(
            self.cal.parse("5 min from now", start),
            (target, pdtContext(pdtContext.ACU_MIN | pdtContext.ACU_NOW)),
        )
        self.assertExpectedResult(
            self.cal.parse("5m from now", start),
            (target, pdtContext(pdtContext.ACU_MIN | pdtContext.ACU_NOW)),
        )
        self.assertExpectedResult(
            self.cal.parse("in 5 minutes", start),
            (target, pdtContext(pdtContext.ACU_MIN)),
        )
        self.assertExpectedResult(
            self.cal.parse("in 5 min", start), (target, pdtContext(pdtContext.ACU_MIN))
        )
        self.assertExpectedResult(
            self.cal.parse("5 minutes", start), (target, pdtContext(pdtContext.ACU_MIN))
        )
        self.assertExpectedResult(
            self.cal.parse("5 min", start), (target, pdtContext(pdtContext.ACU_MIN))
        )
        self.assertExpectedResult(
            self.cal.parse("5m", start), (target, pdtContext(pdtContext.ACU_MIN))
        )

        self.assertExpectedResult(
            self.cal.parse("five minutes from now", start),
            (target, pdtContext(pdtContext.ACU_MIN | pdtContext.ACU_NOW)),
        )
        self.assertExpectedResult(
            self.cal.parse("five min from now", start),
            (target, pdtContext(pdtContext.ACU_MIN | pdtContext.ACU_NOW)),
        )
        self.assertExpectedResult(
            self.cal.parse("in five minutes", start),
            (target, pdtContext(pdtContext.ACU_MIN)),
        )
        self.assertExpectedResult(
            self.cal.parse("in five min", start),
            (target, pdtContext(pdtContext.ACU_MIN)),
        )
        self.assertExpectedResult(
            self.cal.parse("five minutes", start),
            (target, pdtContext(pdtContext.ACU_MIN)),
        )
        self.assertExpectedResult(
            self.cal.parse("five min", start), (target, pdtContext(pdtContext.ACU_MIN))
        )

    def testMinutesBeforeNow(self):
        s = utils.FIXED_NOW
        t = s + datetime.timedelta(minutes=-5)

        start = s.timetuple()
        target = t.timetuple()

        self.assertExpectedResult(
            self.cal.parse("5 minutes before now", start),
            (target, pdtContext(pdtContext.ACU_MIN | pdtContext.ACU_NOW)),
        )
        self.assertExpectedResult(
            self.cal.parse("5 min before now", start),
            (target, pdtContext(pdtContext.ACU_MIN | pdtContext.ACU_NOW)),
        )
        self.assertExpectedResult(
            self.cal.parse("5m before now", start),
            (target, pdtContext(pdtContext.ACU_MIN | pdtContext.ACU_NOW)),
        )
        self.assertExpectedResult(
            self.cal.parse("5 minutes ago", start),
            (target, pdtContext(pdtContext.ACU_MIN)),
        )
        self.assertExpectedResult(
            self.cal.parse("five minutes before now", start),
            (target, pdtContext(pdtContext.ACU_MIN | pdtContext.ACU_NOW)),
        )
        self.assertExpectedResult(
            self.cal.parse("five min before now", start),
            (target, pdtContext(pdtContext.ACU_MIN | pdtContext.ACU_NOW)),
        )

    def testWeekFromNow(self):
        s = utils.FIXED_NOW
        t = s + datetime.timedelta(weeks=1)

        start = s.timetuple()
        target = t.timetuple()

        self.assertExpectedResult(
            self.cal.parse("in 1 week", start),
            (target, pdtContext(pdtContext.ACU_WEEK)),
        )
        self.assertExpectedResult(
            self.cal.parse("1 week from now", start),
            (target, pdtContext(pdtContext.ACU_WEEK | pdtContext.ACU_NOW)),
        )
        self.assertExpectedResult(
            self.cal.parse("in one week", start),
            (target, pdtContext(pdtContext.ACU_WEEK)),
        )
        self.assertExpectedResult(
            self.cal.parse("one week from now", start),
            (target, pdtContext(pdtContext.ACU_WEEK | pdtContext.ACU_NOW)),
        )
        self.assertExpectedResult(
            self.cal.parse("in a week", start),
            (target, pdtContext(pdtContext.ACU_WEEK)),
        )
        self.assertExpectedResult(
            self.cal.parse("a week from now", start),
            (target, pdtContext(pdtContext.ACU_WEEK | pdtContext.ACU_NOW)),
        )
        self.assertExpectedResult(
            self.cal.parse("in 7 days", start), (target, pdtContext(pdtContext.ACU_DAY))
        )
        self.assertExpectedResult(
            self.cal.parse("7 days from now", start),
            (target, pdtContext(pdtContext.ACU_DAY | pdtContext.ACU_NOW)),
        )
        self.assertExpectedResult(
            self.cal.parse("in seven days", start),
            (target, pdtContext(pdtContext.ACU_DAY)),
        )
        self.assertExpectedResult(
            self.cal.parse("seven days from now", start),
            (target, pdtContext(pdtContext.ACU_DAY | pdtContext.ACU_NOW)),
        )
        self.assertEqual(
            _tr(self.cal.parse("next week", start), trunc_hours=True),
            _tr((target, pdtContext(pdtContext.ACU_WEEK)), trunc_hours=True),
        )

    def testNextWeekDay(self):
        start = utils.FIXED_NOW
        target = start + datetime.timedelta(days=4 + 7 - start.weekday())
        start = start.timetuple()
        target = target.timetuple()

        self.assertExpectedResult(
            self.cal.parse("next friday", start),
            (target, pdtContext(pdtContext.ACU_DAY)),
            dateOnly=True,
        )
        self.assertExpectedResult(
            self.cal.parse("next friday?", start),
            (target, pdtContext(pdtContext.ACU_DAY)),
            dateOnly=True,
        )
        self.cal.ptc.StartTimeFromSourceTime = True
        self.assertExpectedResult(
            self.cal.parse("next friday", start),
            (target, pdtContext(pdtContext.ACU_DAY)),
        )

    def testNextWeekDayWithTime(self):
        start = utils.FIXED_NOW
        target = start + datetime.timedelta(days=4 + 7 - start.weekday())
        target = target.replace(hour=13, minute=0, second=0)
        target = target.timetuple()

        self.assertExpectedResult(
            self.cal.parse("next friday at 1pm", start),
            (target, pdtContext(pdtContext.ACU_DAY | pdtContext.ACU_HOUR)),
        )
        self.assertExpectedResult(
            self.cal.parse("1pm next friday", start),
            (target, pdtContext(pdtContext.ACU_DAY | pdtContext.ACU_HOUR)),
        )

        target = start + datetime.timedelta(days=4 - start.weekday())
        target = target.replace(hour=13, minute=0, second=0)
        target = target.timetuple()
        self.assertExpectedResult(
            self.cal.parse("1pm this friday", start),
            (target, pdtContext(pdtContext.ACU_DAY | pdtContext.ACU_HOUR)),
        )

    def testWeekBeforeNow(self):
        s = utils.FIXED_NOW
        t = s + datetime.timedelta(weeks=-1)

        start = s.timetuple()
        target = t.timetuple()

        self.assertEqual(
            _tr(self.cal.parse("1 week before now", start)),
            _tr((target, pdtContext(pdtContext.ACU_WEEK | pdtContext.ACU_NOW))),
        )
        self.assertEqual(
            _tr(self.cal.parse("one week before now", start)),
            _tr((target, pdtContext(pdtContext.ACU_WEEK | pdtContext.ACU_NOW))),
        )
        self.assertEqual(
            _tr(self.cal.parse("a week before now", start)),
            _tr((target, pdtContext(pdtContext.ACU_WEEK | pdtContext.ACU_NOW))),
        )
        self.assertEqual(
            _tr(self.cal.parse("7 days before now", start)),
            _tr((target, pdtContext(pdtContext.ACU_DAY | pdtContext.ACU_NOW))),
        )
        self.assertEqual(
            _tr(self.cal.parse("seven days before now", start)),
            _tr((target, pdtContext(pdtContext.ACU_DAY | pdtContext.ACU_NOW))),
        )
        self.assertEqual(
            _tr(self.cal.parse("1 week ago", start)),
            _tr((target, pdtContext(pdtContext.ACU_WEEK))),
        )
        self.assertEqual(
            _tr(self.cal.parse("a week ago", start)),
            _tr((target, pdtContext(pdtContext.ACU_WEEK))),
        )
        self.assertEqual(
            _tr(self.cal.parse("last week", start), trunc_hours=True),
            _tr((target, pdtContext(pdtContext.ACU_WEEK)), trunc_hours=True),
        )

    def _checkNextMonth(self, s):
        t = self.cal.inc(s, year=1)

        start = s.timetuple()
        target = t.timetuple()

        phrase = "next %s %s" % (calendar.month_name[t.month], t.day)

        self.assertEqual(
            _tr(self.cal.parse(phrase, start)),
            _tr((target, pdtContext(pdtContext.ACU_MONTH | pdtContext.ACU_DAY))),
        )

    def testNextMonth(self):
        # A fixed date, so the result does not depend on the day the tests run
        # (this used to fail on February 28th of a leap year, see #282).
        self._checkNextMonth(datetime.datetime(2026, 3, 15, 10, 15, 0))

    def testNextMonthFromLeapDay(self):
        # "next February 28" from February 29th lands one year ahead (#282).
        self._checkNextMonth(datetime.datetime(2028, 2, 29, 10, 15, 0))

    def testNamedMonthModifierNoDoubleAdvance(self):
        cases = [
            # Non-leap source dates where the month/day already passed this year
            (datetime.datetime(2026, 12, 29, 10, 15), "next march 1", (2027, 3, 1)),
            (datetime.datetime(2026, 12, 29, 10, 15), "next january 5", (2027, 1, 5)),
            (datetime.datetime(2026, 12, 29, 10, 15), "next Sept", (2027, 9, 1)),
            (datetime.datetime(2026, 3, 15, 10, 15), "next march 1", (2027, 3, 1)),
            (datetime.datetime(2026, 1, 15, 10, 15), "next feb 29", (2028, 2, 29)),
            # "last" and "this" keep their existing behavior
            (datetime.datetime(2026, 1, 15, 10, 15), "last jan 1", (2026, 1, 1)),
            (datetime.datetime(2026, 12, 29, 10, 15), "last June", (2026, 6, 1)),
            (datetime.datetime(2026, 12, 29, 10, 15), "this June", (2027, 6, 1)),
            # Explicit year still applies the modifier offset
            (
                datetime.datetime(2028, 2, 29, 10, 15),
                "next February 28 2030",
                (2031, 2, 28),
            ),
        ]
        for s, phrase, expected in cases:
            with self.subTest(start=s.date(), phrase=phrase):
                result, _ = self.cal.parse(phrase, s.timetuple())
                self.assertEqual(result[:3], expected)

    def testSpecials(self):
        s = utils.FIXED_NOW
        t = datetime.datetime(self.yr, self.mth, self.dy, 9, 0, 0) + datetime.timedelta(
            days=1
        )

        start = s.timetuple()
        target = t.timetuple()

        self.assertExpectedResult(
            self.cal.parse("tomorrow", start), (target, pdtContext(pdtContext.ACU_DAY))
        )
        self.assertExpectedResult(
            self.cal.parse("next day", start), (target, pdtContext(pdtContext.ACU_DAY))
        )

        t = datetime.datetime(self.yr, self.mth, self.dy, 9, 0, 0) + datetime.timedelta(
            days=-1
        )
        target = t.timetuple()

        self.assertExpectedResult(
            self.cal.parse("yesterday", start), (target, pdtContext(pdtContext.ACU_DAY))
        )

        t = datetime.datetime(self.yr, self.mth, self.dy, 9, 0, 0)
        target = t.timetuple()

        self.assertExpectedResult(
            self.cal.parse("today", start), (target, pdtContext(pdtContext.ACU_DAY))
        )


if __name__ == "__main__":
    unittest.main()
