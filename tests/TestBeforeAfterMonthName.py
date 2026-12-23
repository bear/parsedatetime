import datetime
import unittest

import parsedatetime as pdt


class TestBeforeAfterMonthName(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar(pdt.Constants('en_US', usePyICU=False))
        self.ref = datetime.datetime(2026, 12, 23, 10)

    def test_offset_from_explicit_year_month_name_date(self):
        cases = {
            '2 days before Jan 1 2027': datetime.datetime(2026, 12, 30, 10),
            '2 days before January 1, 2027': datetime.datetime(2026, 12, 30, 10),
            '2 days after Jan 1 2027': datetime.datetime(2027, 1, 3, 10),
            '2 days before 1/1/2027': datetime.datetime(2026, 12, 30, 10),
            '2 days before 2027-01-01': datetime.datetime(2026, 12, 30, 10),
            'Jan 1 2027': datetime.datetime(2027, 1, 1, 10),
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                result, _ = self.cal.parseDT(source, self.ref)
                self.assertEqual(result, expected)

    def test_offset_from_yearless_month_name_date(self):
        cases = {
            '2 days before Jan 1': datetime.datetime(2026, 12, 30, 10),
            '2 days after Jan 1': datetime.datetime(2027, 1, 3, 10),
            '2 days before Dec 25': datetime.datetime(2026, 12, 23, 10),
            '3 days before June 1': datetime.datetime(2027, 5, 29, 10),
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                result, _ = self.cal.parseDT(source, self.ref)
                self.assertEqual(result, expected)


if __name__ == "__main__":
    unittest.main()
