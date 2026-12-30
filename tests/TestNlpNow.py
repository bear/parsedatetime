# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

import datetime
import unittest

import parsedatetime as pdt
from parsedatetime.context import pdtContext

from .utils import FIXED_NOW


class TestNlpNow(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar(pdt.Constants(localeID="en_US", usePyICU=False))

    def testRelativeNow(self):
        cases = (
            (
                "1 year from now",
                FIXED_NOW.replace(year=FIXED_NOW.year + 1),
                pdtContext.ACU_YEAR,
            ),
            (
                "a week from now",
                FIXED_NOW + datetime.timedelta(weeks=1),
                pdtContext.ACU_WEEK,
            ),
            (
                "5 minutes before now",
                FIXED_NOW - datetime.timedelta(minutes=5),
                pdtContext.ACU_MIN,
            ),
            (
                "5 minutes after RIGHT NOW",
                FIXED_NOW + datetime.timedelta(minutes=5),
                pdtContext.ACU_MIN,
            ),
        )
        for phrase, expected, unit in cases:
            with self.subTest(phrase=phrase):
                text = f"Remind me {phrase}, please."
                (match,) = self.cal.nlp(text, FIXED_NOW)
                self.assertEqual(
                    match,
                    (
                        expected,
                        pdtContext(unit | pdtContext.ACU_NOW),
                        10,
                        10 + len(phrase),
                        phrase,
                    ),
                )

    def testNowInProse(self):
        for text in ("Not now, thanks", "Call me now", "from now on", "right now"):
            with self.subTest(text=text):
                self.assertIsNone(self.cal.nlp(text, FIXED_NOW))
        (match,) = self.cal.nlp("It is now 5pm", FIXED_NOW)
        self.assertEqual(match[2:], (10, 13, "5pm"))

    def testWordBoundary(self):
        (match,) = self.cal.nlp("a week from nowhere", FIXED_NOW)
        self.assertEqual(match[4], "a week from")

    def testNegativeQuantityAfterDate(self):
        for phrase in ("-5 minutes from now", "-5m from now"):
            with self.subTest(phrase=phrase):
                text = f"tomorrow; {phrase}"
                _, match = self.cal.nlp(text, FIXED_NOW)
                self.assertEqual(match[0], FIXED_NOW - datetime.timedelta(minutes=5))
                self.assertEqual(match[2:], (10, len(text), phrase))
