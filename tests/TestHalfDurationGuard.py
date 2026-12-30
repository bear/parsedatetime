# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
_halvesAsDecimals() skips CRE_HALFDURATION unless CRE_ANDAHALF finds the "and a
half" text (issue #461), so CRE_ANDAHALF must match whenever CRE_HALFDURATION does
"""

import itertools
import unittest

import parsedatetime as pdt

LOCALES = ("en_US", "en_AU", "en_GB", "de_DE", "es", "fr_FR", "nl_NL", "pt_BR", "ru_RU")


class test(unittest.TestCase):
    def testGuardMatchesWheneverHalfDurationDoes(self):
        for name in LOCALES:
            with self.subTest(locale=name):
                ptc = pdt.Constants(name, usePyICU=False)
                units = [u for group in ptc.locale.units.values() for u in group]
                numbers = [
                    "1",
                    "2",
                    "10",
                    "1.5",
                    "an",
                    "a",
                    *list(ptc.locale.numbers)[:6],
                ]
                matched = 0
                for number, unit, tail in itertools.product(
                    numbers,
                    units[:25],
                    (
                        "",
                        " and a half",
                        " AND  A HALF",
                        " and a half of it",
                        " and a half-day",
                        " e meia",
                        " E  MEIO",
                        " e meia-noite",
                    ),
                ):
                    text = f"in {number} {unit}{tail} please".lower()
                    if ptc._cre_halfduration.search(text):
                        matched += 1
                        self.assertTrue(ptc._cre_andahalf.search(text), text)
                if ptc.RE_ANDAHALF:
                    self.assertTrue(matched)

    def testTextWithoutAndAHalfIsReturnedAsIs(self):
        cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))
        for text in ("", "tomorrow", "in 2 hours", "1.5 hours", "half an hour"):
            self.assertEqual(cal._halvesAsDecimals(text), text)

    def testAndAHalfIsStillRewritten(self):
        cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))
        self.assertEqual(cal._halvesAsDecimals("in 2 hours and a half"), "in 2.5 hours")
        self.assertEqual(cal._halvesAsDecimals("in 1 day and a half"), "in 1.5 day")
        self.assertEqual(cal._halvesAsDecimals("in 2 and a half hours"), "in 2.5 hours")
