# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

import datetime
import unittest

import parsedatetime as pdt


class TestBritishLocale(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar(pdt.Constants("en_GB", usePyICU=False))
        self.start = datetime.datetime(2021, 1, 15, 12)

    def test_locale_is_built_in(self):
        self.assertEqual(self.cal.ptc.localeID, "en_GB")

    def test_day_first_dates(self):
        for text in (
            "2/5/2021",
            "02-05-2021",
            "2.5.21",
            "2/5",
            "2 May 2021",
            "May 2, 2021",
        ):
            with self.subTest(text=text):
                result, _ = self.cal.parseDT(text, self.start)
                self.assertEqual(result.date(), datetime.date(2021, 5, 2))


if __name__ == "__main__":
    unittest.main()
