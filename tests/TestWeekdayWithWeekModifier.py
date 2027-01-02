# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test that a weekday before or after "next week" is applied to the week it names
"""

import datetime
import time
import unittest

import parsedatetime as pdt


class test(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar()
        # Tuesday 2026-12-22
        self.start = time.struct_time((2026, 12, 22, 9, 30, 0, 1, 356, 0))

    def testWeekdayBeforeNextWeek(self):
        # Monday of the week after the current one (weeks start on Monday)
        result, ctx = self.cal.parse("Monday next week at 10am", self.start)
        self.assertEqual(result[:5], (2026, 12, 28, 10, 0), result)

    def assertParses(self, text, expected):
        # Wednesday 2026-12-23
        start = datetime.datetime(2026, 12, 23, 10, 0).timetuple()
        result, _ = self.cal.parse(text, start)
        self.assertEqual(result[:5], expected, text)

    def testWeekdayAfterWeek(self):
        self.assertParses("next week monday", (2026, 12, 28, 9, 0))
        self.assertParses("next week on friday", (2027, 1, 1, 9, 0))
        self.assertParses("next week friday", (2027, 1, 1, 9, 0))
        self.assertParses("last week friday", (2026, 12, 18, 9, 0))

    def testWeekdayAfterWeekWithTime(self):
        self.assertParses("next week monday at 5pm", (2026, 12, 28, 17, 0))
        self.assertParses("next week on friday at 9:30", (2027, 1, 1, 9, 30))

    def testWeekdayAfterWeekWithDate(self):
        # A date given in full still decides the day
        self.assertParses("next week mon 4 jan", (2027, 1, 4, 9, 0))

    def testWeekWithoutAdjacentWeekday(self):
        self.assertParses("next week", (2026, 12, 30, 9, 0))
        self.assertParses("next week at 5pm", (2026, 12, 30, 17, 0))
        self.assertParses("friday next week", (2027, 1, 1, 9, 0))
        # Only a weekday next to the modifier belongs to it
        self.assertParses("meet next week and call me friday", (2026, 12, 30, 9, 0))

    def testWeekdayBeforeWeeksAgo(self):
        self.assertParses("monday 3 weeks ago", (2026, 11, 30, 10, 0))
        self.assertParses("sunday 2 weeks ago", (2026, 12, 13, 10, 0))
        self.assertParses("friday, a week ago", (2026, 12, 18, 10, 0))
        self.assertParses("monday 3w ago at 5pm", (2026, 11, 30, 17, 0))
        self.assertParses("monday 2 weeks from now", (2027, 1, 4, 10, 0))
        # Not directly before the weeks, or not a number of weeks
        self.assertParses("call monday or 3 weeks ago", (2026, 12, 2, 10, 0))
        self.assertParses("monday 3 days ago", (2026, 12, 20, 10, 0))

    def testNlpWeekdayAfterWeek(self):
        start = datetime.datetime(2026, 12, 23, 10, 0).timetuple()
        text = "Meet next week on Friday at 5pm please"
        ((found, _, begin, end, matched),) = self.cal.nlp(text, start)
        self.assertEqual(found, datetime.datetime(2027, 1, 1, 17, 0))
        self.assertEqual((begin, end), (5, 31))
        self.assertEqual(matched, "next week on Friday at 5pm")
