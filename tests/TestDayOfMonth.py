import datetime
import unittest

import parsedatetime as pdt
from parsedatetime.context import pdtContext


class TestDayOfMonth(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar(pdt.Constants('en_US', usePyICU=False))
        self.ref = datetime.datetime(2026, 12, 23, 10)

    def check(self, source, *expected):
        with self.subTest(source=source):
            result, context = self.cal.parseDT(source, self.ref)
            self.assertEqual(result, datetime.datetime(*expected))
            return context

    def test_day_of_month_name(self):
        for source in ('7th December', '7th of December', '7 of December', '7th of Dec'):
            context = self.check(source, 2027, 12, 7, 10)
            self.assertEqual(context, pdtContext(pdtContext.ACU_MONTH | pdtContext.ACU_DAY))
        self.check('7th of December, 2028', 2028, 12, 7, 10)
        self.check('Monday, 7th of December 2026', 2026, 12, 7, 10)
        self.check('7th of December at 5pm', 2027, 12, 7, 17)

    def test_day_of_month_name_nlp(self):
        matches = self.cal.nlp('see you on the 7th of December', self.ref)
        self.assertEqual([(m[0], m[4].strip()) for m in matches],
                         [(datetime.datetime(2027, 12, 7, 10), '7th of December')])

    def test_day_before_next_month(self):
        for source in ('7th next month', 'the 7th of next month'):
            context = self.check(source, 2027, 1, 7, 9)
            self.assertEqual(context, pdtContext(pdtContext.ACU_MONTH | pdtContext.ACU_DAY))
        self.check('7th last month', 2026, 11, 7, 9)
        self.check('7th next month at 5pm', 2027, 1, 7, 17)
        self.check('5pm 7th next month', 2027, 1, 7, 17)

    def test_day_before_this_month(self):
        for source in ('5th this month', 'the 5th of this month'):
            context = self.check(source, 2026, 12, 5, 9)
            self.assertEqual(context, pdtContext(pdtContext.ACU_MONTH | pdtContext.ACU_DAY))
        self.check('1st of this month', 2026, 12, 1, 9)
        self.check('5th this month at 5pm', 2026, 12, 5, 17)
        self.check('5pm 5th this month', 2026, 12, 5, 17)
        self.check('this month', 2026, 12, 31, 9)
        self.check('end of this month', 2026, 12, 31, 9)
        self.check('5th end of month', 2026, 12, 31, 9)

    def test_spelled_out_day_before_this_month(self):
        self.check('the first day of this month at midnight', 2026, 12, 1)
        self.check('the fifth day of next month', 2027, 1, 5, 9)

    def test_no_such_day_is_ignored(self):
        for source in ('next month', '00th next month', '32nd next month'):
            context = self.check(source, 2027, 1, 1, 9)
            self.assertEqual(context, pdtContext(pdtContext.ACU_MONTH))
        self.check('31st last month', 2026, 11, 1, 9)


if __name__ == "__main__":
    unittest.main()
