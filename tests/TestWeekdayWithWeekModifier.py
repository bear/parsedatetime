# -*- coding: utf-8 -*-
"""
Test that a weekday before "next week" is applied to the week it names
"""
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
        result, ctx = self.cal.parse('Monday next week at 10am', self.start)
        self.assertEqual(result[:5], (2026, 12, 28, 10, 0), result)
