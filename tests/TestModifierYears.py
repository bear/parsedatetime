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


if __name__ == "__main__":
    unittest.main()
