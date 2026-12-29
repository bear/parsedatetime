# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

import datetime
import unittest

import parsedatetime as pdt


class TestModifierWeeks(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))
        self.ref = datetime.datetime(2026, 12, 23, 10)

    def test_modifier_with_number_of_weeks(self):
        cases = {
            "in 2 weeks": datetime.datetime(2027, 1, 6, 10),
            "next 2 weeks": datetime.datetime(2027, 1, 6, 9),
            "next 1 week": datetime.datetime(2026, 12, 30, 9),
            "last 2 weeks": datetime.datetime(2026, 12, 9, 9),
            "after 2 weeks": datetime.datetime(2027, 1, 6, 9),
            "before 2 weeks": datetime.datetime(2026, 12, 9, 9),
            "previous 2 weeks": datetime.datetime(2026, 12, 9, 9),
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                result, _ = self.cal.parseDT(source, self.ref)
                self.assertEqual(result, expected)

    def test_weekday_in_this_week(self):
        # the source is a Wednesday
        cases = {
            ("en_US", "Monday this week"): datetime.datetime(2026, 12, 21, 9),
            ("en_US", "this week on Monday"): datetime.datetime(2026, 12, 21, 9),
            ("en_US", "Thursday this week at 3pm"): datetime.datetime(2026, 12, 24, 15),
            ("en_US", "Friday this week"): datetime.datetime(2026, 12, 25, 9),
            ("en_US", "Sunday this week"): datetime.datetime(2026, 12, 27, 9),
            ("de_DE", "Donnerstag dieser Woche"): datetime.datetime(2026, 12, 24, 9),
            ("fr_FR", "jeudi cette semaine"): datetime.datetime(2026, 12, 24, 9),
            ("nl_NL", "donderdag deze week"): datetime.datetime(2026, 12, 24, 9),
            # without a weekday it is still the end of the work week
            ("en_US", "this week"): datetime.datetime(2026, 12, 25, 17),
            ("en_US", "Monday end of week"): datetime.datetime(2026, 12, 25, 17),
        }
        for (locale, source), expected in cases.items():
            with self.subTest(source=source):
                cal = pdt.Calendar(pdt.Constants(locale, usePyICU=False))
                result, _ = cal.parseDT(source, self.ref)
                self.assertEqual(result, expected)
                (match,) = cal.nlp(source, self.ref)
                self.assertEqual((match[0], match[4]), (expected, source))


if __name__ == "__main__":
    unittest.main()
