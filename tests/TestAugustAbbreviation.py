# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test that "ago", short for "agosto", is read as August in Spanish and Portuguese
"""

import datetime
import unittest

import parsedatetime as pdt


class TestAugustAbbreviation(unittest.TestCase):
    def setUp(self):
        self.start = datetime.datetime(2026, 12, 23, 10, 17, 5)

    def test_ago_is_august(self):
        for locale in ("es", "pt_BR"):
            cal = pdt.Calendar(pdt.Constants(locale, usePyICU=False))
            for text, target in (
                ("9 ago 2026", datetime.datetime(2026, 8, 9, 10, 17, 5)),
                ("9 ago 2026 14:30", datetime.datetime(2026, 8, 9, 14, 30)),
                ("ago 9, 2026", datetime.datetime(2026, 8, 9, 10, 17, 5)),
                ("9 ago", datetime.datetime(2027, 8, 9, 10, 17, 5)),
            ):
                with self.subTest(locale=locale, text=text):
                    result, _ = cal.parseDT(text, self.start)
                    self.assertEqual(result, target)

    def test_ago_is_still_a_modifier_in_english(self):
        # the Spanish and Portuguese locales start from the English data
        for locale in ("es", "pt_BR"):
            pdt.Constants(locale, usePyICU=False)
        cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))
        result, _ = cal.parseDT("2 days ago", self.start)
        self.assertEqual(result, datetime.datetime(2026, 12, 21, 10, 17, 5))


if __name__ == "__main__":
    unittest.main()
