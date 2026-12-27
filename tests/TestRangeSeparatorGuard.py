# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
evalRanges() skips its eight range patterns unless CRE_RANGESEP finds the range
separator (issue #461), so CRE_RANGESEP must match whenever one of them does
"""

import itertools
import unittest

import parsedatetime as pdt

LOCALES = ("en_US", "en_AU", "en_GB", "de_DE", "es", "fr_FR", "nl_NL", "pt_BR", "ru_RU")
NAMES = (
    "_cre_timerng1",
    "_cre_timerng2",
    "_cre_timerng3",
    "_cre_timerng4",
    "_cre_daterng1",
    "_cre_daterng2",
    "_cre_daterng3",
    "_cre_daterng4",
)


class test(unittest.TestCase):
    def testGuardMatchesWheneverARangePatternDoes(self):
        for locale in LOCALES:
            with self.subTest(locale=locale):
                ptc = pdt.Constants(locale, usePyICU=False)
                months = list(ptc.locale.Months)[:4] + list(ptc.locale.shortMonths)[:4]
                texts = ["4-5pm", "4:30-5pm", "4 - 5", "4:00:55 pm - 5:90:44 am"]
                texts += ["06/07/06 - 08/09/06", "6-7", "25 - 31 " + months[0]]
                for a, b, sep in itertools.product(
                    ("1", "5th", "31"),
                    ("2", "13th", "30"),
                    ("-", " - ", "\u2013", " to "),
                ):
                    for month in months:
                        texts += [
                            f"{month} {a}{sep}{b}",
                            f"{a}{sep}{b} {month}",
                            f"{month} {a}{sep}{month} {b}, 2026",
                        ]
                    texts += [
                        f"{a}:00{sep}{b}:30",
                        f"{a}pm{sep}{b}pm",
                        f"{a}{sep}{b}pm",
                    ]
                matched = 0
                for text in texts:
                    text = text.lower()
                    for name in NAMES:
                        if getattr(ptc, name).search(text):
                            matched += 1
                            self.assertTrue(
                                ptc._cre_rangesep.search(text), (name, text)
                            )
                self.assertTrue(matched)

    def testTextWithoutASeparatorHasNoRange(self):
        cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))
        start = (2026, 12, 23, 10, 0, 37, 2, 357, -1)
        for text in ("", "tomorrow", "5pm", "next friday at 5pm", "march 5 to march 9"):
            with self.subTest(text=text):
                self.assertIsNone(cal.ptc._cre_rangesep.search(text))
                self.assertEqual(cal.evalRanges(text, start)[2], 0)

    def testRangesAreStillFound(self):
        cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))
        start = (2026, 12, 23, 10, 0, 37, 2, 357, -1)
        for text in ("4-5pm", "march 1 - 5", "25 - 31 december", "06/07/06 - 08/09/06"):
            with self.subTest(text=text):
                self.assertTrue(cal.evalRanges(text, start)[2])
