# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

import datetime
import unittest

import parsedatetime as pdt


class TestModifierYears(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))
        self.ref = datetime.datetime(2026, 12, 23, 10)

    def test_modifier_with_number_of_years(self):
        cases = {
            "2 years ago": datetime.datetime(2024, 12, 23, 10),
            "next 2 years": datetime.datetime(2028, 12, 23, 9),
            "last 2 years": datetime.datetime(2024, 12, 23, 9),
            "previous 2 years": datetime.datetime(2024, 12, 23, 9),
            "before 2 years": datetime.datetime(2024, 12, 23, 9),
            "last 1 year": datetime.datetime(2025, 12, 23, 9),
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                result, _ = self.cal.parseDT(source, self.ref)
                self.assertEqual(result, expected)

    def test_leap_day_clamps_to_feb_28(self):
        leap = datetime.datetime(2024, 2, 29, 10)
        self.assertEqual(
            self.cal.parseDT("last 1 year", leap)[0],
            datetime.datetime(2023, 2, 28, 9),
        )

    def test_last_durations_go_back(self):
        cases = {
            "last 5 hours": datetime.datetime(2026, 12, 23, 5),
            "the past 30 minutes": datetime.datetime(2026, 12, 23, 9, 30),
            "previous 45 seconds": datetime.datetime(2026, 12, 23, 9, 59, 15),
            "last 24h": datetime.datetime(2026, 12, 22, 10),
            "last 1.5 hours": datetime.datetime(2026, 12, 23, 8, 30),
            "last 1 hour and 30 minutes": datetime.datetime(2026, 12, 23, 8, 30),
            "last two hours": datetime.datetime(2026, 12, 23, 8),
            "last two days": datetime.datetime(2026, 12, 21, 9),
            "past three weeks": datetime.datetime(2026, 12, 2, 9),
            "last two months": datetime.datetime(2026, 10, 1, 9),
            "last five years": datetime.datetime(2021, 12, 23, 9),
            "last 2 weeks at 5pm": datetime.datetime(2026, 12, 9, 17),
            "last 5 years of my life": datetime.datetime(2021, 12, 23, 10),
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                result, _ = self.cal.parseDT(source, self.ref)
                self.assertEqual(result, expected)

    def test_last_durations_go_back_in_nlp(self):
        (match,) = self.cal.nlp("Sales in the last 24 hours were good", self.ref)
        self.assertEqual(match[0], datetime.datetime(2026, 12, 22, 10))
        self.assertEqual(match[4], "last 24 hours")

    def test_other_durations_are_unchanged(self):
        cases = {
            "next 5 hours": datetime.datetime(2026, 12, 23, 15),
            "meetings last an hour": datetime.datetime(2026, 12, 23, 11),
            "last 5 minutes before noon": datetime.datetime(2026, 12, 23, 11, 55),
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                result, _ = self.cal.parseDT(source, self.ref)
                self.assertEqual(result, expected)


if __name__ == "__main__":
    unittest.main()
