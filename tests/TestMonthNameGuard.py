# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
CRE_DATE3 is skipped when CRE_MONTHNAME finds no month name (issue #466), so
CRE_MONTHNAME must match whenever CRE_DATE3 does
"""

import unittest

import parsedatetime as pdt

LOCALES = (
    "en_US",
    "en_AU",
    "en_GB",
    "de_DE",
    "es",
    "fr_FR",
    "nl_NL",
    "pt_BR",
    "ru_RU",
)


class test(unittest.TestCase):
    def testGuardMatchesWheneverDateDoes(self):
        for name in LOCALES:
            with self.subTest(locale=name):
                ptc = pdt.Constants(name, usePyICU=False)
                names = list(ptc.locale.Months) + list(ptc.locale.shortMonths)
                self.assertTrue(names)
                matched = 0
                for month in names:
                    month = month.lower()
                    for text in (
                        month,
                        "5 " + month,
                        month + " 5",
                        "5 " + month + " 2027",
                        "x " + month + " 5, 2027 y",
                    ):
                        if ptc._cre_date3.search(text):
                            matched += 1
                            self.assertTrue(ptc._cre_monthname.search(text), text)
                self.assertTrue(matched)

    def testGuardIgnoresTextWithoutAMonth(self):
        ptc = pdt.Constants("en_US", usePyICU=False)
        for text in ("", "   ", "tomorrow at 5pm", "next friday", "5 days ago"):
            self.assertIsNone(ptc._cre_monthname.search(text), text)
            self.assertIsNone(ptc._cre_date3.search(text), text)
