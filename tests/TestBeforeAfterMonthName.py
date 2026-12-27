# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

import datetime
import unittest

import parsedatetime as pdt


class TestBeforeAfterMonthName(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))
        self.ref = datetime.datetime(2026, 12, 23, 10)

    def test_offset_from_explicit_year_month_name_date(self):
        cases = {
            "2 days before Jan 1 2027": datetime.datetime(2026, 12, 30, 10),
            "2 days before January 1, 2027": datetime.datetime(2026, 12, 30, 10),
            "2 days after Jan 1 2027": datetime.datetime(2027, 1, 3, 10),
            "2 days before 1/1/2027": datetime.datetime(2026, 12, 30, 10),
            "2 days before 2027-01-01": datetime.datetime(2026, 12, 30, 10),
            "Jan 1 2027": datetime.datetime(2027, 1, 1, 10),
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                result, _ = self.cal.parseDT(source, self.ref)
                self.assertEqual(result, expected)

    def test_offset_from_date_with_weekday(self):
        cases = {
            "2 days before Friday, January 1, 2027": datetime.datetime(
                2026, 12, 30, 10
            ),
            "2 days after Fri Jan 1 2027": datetime.datetime(2027, 1, 3, 10),
            "2 weeks from Friday, 1 January 2027": datetime.datetime(2027, 1, 15, 10),
            "2 days before Friday, 1/1/2027": datetime.datetime(2026, 12, 30, 10),
            "2 days before Friday, 2027-01-01": datetime.datetime(2026, 12, 30, 10),
            "2 days before Friday, January 1": datetime.datetime(2026, 12, 30, 10),
            "2 days before Friday, January 1, 2027 at 5pm": datetime.datetime(
                2026, 12, 30, 17
            ),
            "2 days after Friday 5pm": datetime.datetime(2026, 12, 27, 17),
            "Friday, January 1, 2027": datetime.datetime(2027, 1, 1, 10),
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                result, _ = self.cal.parseDT(source, self.ref)
                self.assertEqual(result, expected)

    def test_offset_from_yearless_month_name_date(self):
        cases = {
            "2 days before Jan 1": datetime.datetime(2026, 12, 30, 10),
            "2 days after Jan 1": datetime.datetime(2027, 1, 3, 10),
            "2 days before Dec 25": datetime.datetime(2026, 12, 23, 10),
            "3 days before June 1": datetime.datetime(2027, 5, 29, 10),
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                result, _ = self.cal.parseDT(source, self.ref)
                self.assertEqual(result, expected)

    def test_unit_without_a_number(self):
        cases = {
            "day after tomorrow": datetime.datetime(2026, 12, 25, 9),
            "day before yesterday": datetime.datetime(2026, 12, 21, 9),
            "day before yesterday at 5pm": datetime.datetime(2026, 12, 21, 17),
            "day before Friday": datetime.datetime(2026, 12, 24, 9),
            "day after next Friday": datetime.datetime(2027, 1, 2, 9),
            "week after Jan 5": datetime.datetime(2027, 1, 12, 10),
            "day before 2027-01-05": datetime.datetime(2027, 1, 4, 10),
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(
                    self.cal.parseDT("the " + source, self.ref)[0], expected
                )
                ((result, _, start, end, text),) = self.cal.nlp(
                    "Due the " + source, self.ref
                )
                self.assertEqual(
                    (result, start, end, text), (expected, 8, 8 + len(source), source)
                )

    def test_unit_without_a_number_or_a_date(self):
        for source in ("the day after", "the day after we met", "day of rest"):
            with self.subTest(source=source):
                self.assertEqual(self.cal.parseDT(source, self.ref)[0], self.ref)
                self.assertIsNone(self.cal.nlp(source, self.ref))


if __name__ == "__main__":
    unittest.main()
