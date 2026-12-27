# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
_partialParseModifier() only runs the "no number" CRE_UNITS substitution on text
with "before" or "after" in it (issue #461), so that substitution must leave
any other text unchanged
"""

import unittest

import parsedatetime as pdt


class test(unittest.TestCase):
    def setUp(self):
        self.ptc = pdt.Constants("en_US", usePyICU=False)

    def substitute(self, text):
        return self.ptc._cre_units.sub(
            lambda m: (
                "1 " + m.group() if m.group("qty") == m.group("units") else m.group()
            ),
            text,
        )

    def testTextWithoutBeforeOrAfterIsUnchanged(self):
        for text in (
            "",
            "day",
            "the day",
            "-day",
            "- day",
            "1 day",
            "a day and a half",
            "day and a half",
            "the day then tomorrow",
            "week next friday",
            "3 weeks from now",
            "an hour from now",
            "second",
            "year of the rat",
            "last month",
            "month january",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.substitute(text), text)

    def testNoNumberReadingNeedsBeforeOrAfter(self):
        for text in ("the day after tomorrow", "the week before next friday"):
            with self.subTest(text=text):
                self.assertNotEqual(self.substitute(text), text)
                self.assertTrue("before" in text or "after" in text)

    def testGuardedResultsMatchEveryCase(self):
        cal = pdt.Calendar()
        start = (2026, 12, 23, 10, 0, 37, 2, 357, -1)
        self.assertEqual(
            cal.parse("the day after tomorrow", start)[0][:3], (2026, 12, 25)
        )
        self.assertEqual(
            cal.parse("THE DAY AFTER TOMORROW", start)[0][:3], (2026, 12, 25)
        )
