# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

import datetime
import unittest

import parsedatetime as pdt
from parsedatetime.context import pdtContext


class TestDayOfMonth(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))
        self.ref = datetime.datetime(2026, 12, 23, 10)

    def check(self, source, *expected):
        with self.subTest(source=source):
            result, context = self.cal.parseDT(source, self.ref)
            self.assertEqual(result, datetime.datetime(*expected))
            return context

    def test_day_of_month_name(self):
        for source in (
            "7th December",
            "7th of December",
            "7 of December",
            "7th of Dec",
        ):
            context = self.check(source, 2027, 12, 7, 10)
            self.assertEqual(
                context, pdtContext(pdtContext.ACU_MONTH | pdtContext.ACU_DAY)
            )
        self.check("7th of December, 2028", 2028, 12, 7, 10)
        self.check("Monday, 7th of December 2026", 2026, 12, 7, 10)
        self.check("7th of December at 5pm", 2027, 12, 7, 17)

    def test_day_of_month_name_nlp(self):
        matches = self.cal.nlp("see you on the 7th of December", self.ref)
        self.assertEqual(
            [(m[0], m[4].strip()) for m in matches],
            [(datetime.datetime(2027, 12, 7, 10), "7th of December")],
        )

    def test_day_before_next_month(self):
        for source in ("7th next month", "the 7th of next month"):
            context = self.check(source, 2027, 1, 7, 9)
            self.assertEqual(
                context, pdtContext(pdtContext.ACU_MONTH | pdtContext.ACU_DAY)
            )
        self.check("7th last month", 2026, 11, 7, 9)
        self.check("7th next month at 5pm", 2027, 1, 7, 17)
        self.check("5pm 7th next month", 2027, 1, 7, 17)

    def test_day_before_this_month(self):
        for source in ("5th this month", "the 5th of this month"):
            context = self.check(source, 2026, 12, 5, 9)
            self.assertEqual(
                context, pdtContext(pdtContext.ACU_MONTH | pdtContext.ACU_DAY)
            )
        self.check("1st of this month", 2026, 12, 1, 9)
        self.check("5th this month at 5pm", 2026, 12, 5, 17)
        self.check("5pm 5th this month", 2026, 12, 5, 17)
        self.check("this month", 2026, 12, 31, 9)
        self.check("end of this month", 2026, 12, 31, 9)
        self.check("5th end of month", 2026, 12, 31, 9)

    def test_day_without_suffix_before_relative_month(self):
        # https://github.com/bear/parsedatetime/issues/190
        self.check("25 of last month", 2026, 11, 25, 9)
        self.check("the 7 of next month at 5pm", 2027, 1, 7, 17)
        self.check("5 of this month", 2026, 12, 5, 9)
        # a number needs "of" to be a day
        self.check("7 next month", 2027, 1, 1, 9)

    def check_nlp(self, source, *expected):
        with self.subTest(source=source):
            matches = self.cal.nlp(source, self.ref)
            self.assertEqual([(m[0], m[4]) for m in matches], list(expected))
            for m in matches:
                self.assertEqual(source[m[2] : m[3]], m[4])

    def test_day_before_relative_month_nlp(self):
        # https://github.com/bear/parsedatetime/issues/190
        dt = datetime.datetime
        self.check_nlp("25 of last month", (dt(2026, 11, 25, 9), "25 of last month"))
        self.check_nlp(
            "Rent is due on the 3rd of next month at 5pm, ok?",
            (dt(2027, 1, 3, 17), "3rd of next month at 5pm"),
        )
        self.check_nlp(
            "Paid on the 5th of this month", (dt(2026, 12, 5, 9), "5th of this month")
        )
        self.check_nlp("5pm 7th next month", (dt(2027, 1, 7, 17), "5pm 7th next month"))
        self.check_nlp(
            "From the 25th of last month to the 7th of next month.",
            (dt(2026, 11, 25, 9), "25th of last month"),
            (dt(2027, 1, 7, 9), "7th of next month"),
        )
        self.check_nlp(
            "25th of past month", (dt(2026, 11, 25, 9), "25th of past month")
        )
        self.check_nlp(
            "Rent is due on the first day of next month at 5pm",
            (dt(2027, 1, 1, 17), "first day of next month at 5pm"),
        )

    def test_other_text_before_relative_month_nlp(self):
        first = datetime.datetime(2027, 1, 1, 9)
        for source in (
            "I'm away until the 5th. Next month I'm back",
            "I am away until the 5th, next month I am back",
            "order 7 next month",
            "3 of next month's trips",
        ):
            self.check_nlp(source, (first, source[source.lower().index("next") :][:10]))
        self.check_nlp(
            "5th end of next month",
            (datetime.datetime(2027, 1, 31, 9), "end of next month"),
        )
        self.check_nlp(
            "5th last day of next month",
            (datetime.datetime(2027, 1, 31, 9), "last day of next month"),
        )

    def test_spelled_out_day_before_this_month(self):
        self.check("the first day of this month at midnight", 2026, 12, 1)
        self.check("the fifth day of next month", 2027, 1, 5, 9)

    def test_no_such_day_is_ignored(self):
        for source in ("next month", "00th next month", "32nd next month"):
            context = self.check(source, 2027, 1, 1, 9)
            self.assertEqual(context, pdtContext(pdtContext.ACU_MONTH))
        self.check("31st last month", 2026, 11, 1, 9)


if __name__ == "__main__":
    unittest.main()
