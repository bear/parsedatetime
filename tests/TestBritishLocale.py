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

    def test_24_hour_clock(self):
        self.assertTrue(self.cal.ptc.uses24)
        for text in ("17:30", "1730", "17:30:00", "at 17:30"):
            with self.subTest(text=text):
                result, _ = self.cal.parseDT(text, self.start)
                self.assertEqual(result, datetime.datetime(2021, 1, 15, 17, 30))

    def test_12_hour_clock(self):
        # ICU says en_GB has no AM and PM; "5pm" is still everyday British usage
        self.assertTrue(self.cal.ptc.usesMeridian)
        for text in ("5:30pm", "5:30 PM", "5:30 p.m.", "at 5:30pm"):
            with self.subTest(text=text):
                result, _ = self.cal.parseDT(text, self.start)
                self.assertEqual(result, datetime.datetime(2021, 1, 15, 17, 30))
        result, _ = self.cal.parseDT("9am", self.start)
        self.assertEqual(result, datetime.datetime(2021, 1, 15, 9))

    def test_australian_clock_is_unchanged(self):
        ptc = pdt.Constants("en_AU", usePyICU=False)
        self.assertFalse(ptc.uses24)
        self.assertTrue(ptc.usesMeridian)


if __name__ == "__main__":
    unittest.main()
