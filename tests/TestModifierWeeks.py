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


if __name__ == "__main__":
    unittest.main()
