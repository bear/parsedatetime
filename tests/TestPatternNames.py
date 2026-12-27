# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
The compiled patterns on Constants keep working under their public names

parsedatetime reads its patterns under private names (_cre_date3) and the
public CRE_* names, cre_source, cre_keys and re_option refer to the same
objects (issue #467).
"""

import copy
import re
import unittest

import parsedatetime as pdt


class test(unittest.TestCase):
    def setUp(self):
        self.ptc = pdt.Constants("en_US", usePyICU=False)

    def testPublicNamesAreTheSamePatterns(self):
        for name in self.ptc.cre_keys:
            with self.subTest(name):
                private = "_cre_" + name[4:].lower()
                self.assertIs(getattr(self.ptc, name), getattr(self.ptc, private))

    def testEveryPatternHasAPublicName(self):
        self.assertEqual(set(pdt._CRE_NAMES), self.ptc.cre_keys)
        self.assertEqual(self.ptc.cre_keys, set(self.ptc.cre_source))

    def testPatternsAreBuiltFromTheSourceAndOptions(self):
        self.assertIs(self.ptc.cre_source, self.ptc._cre_source)
        self.assertEqual(self.ptc.re_option, re.IGNORECASE | re.VERBOSE)
        compiled = re.compile(self.ptc.cre_source["CRE_DATE3"], self.ptc.re_option)
        self.assertEqual(self.ptc.CRE_DATE3.pattern, compiled.pattern)
        self.assertEqual(self.ptc.CRE_DATE3.flags, compiled.flags)

    def testAssigningAPatternReplacesTheOneInUse(self):
        cal = pdt.Calendar(self.ptc)
        self.assertGreater(cal.parse("next week")[1].accuracy, 0)
        self.ptc.CRE_MODIFIER = re.compile(r"(?!x)x")  # matches nothing
        self.assertIs(self.ptc._cre_modifier, self.ptc.CRE_MODIFIER)
        self.assertEqual(cal.parse("next week")[1].accuracy, 0)

    def testChangingTheSourceBeforeFirstUseIsUsed(self):
        ptc = pdt.Constants("en_US", usePyICU=False)
        ptc.cre_source["CRE_DATE3"] = r"zzz"
        self.assertEqual(ptc.CRE_DATE3.pattern, "zzz")

    def testShallowCopyKeepsThePatterns(self):
        self.ptc.CRE_UNITS
        clone = copy.copy(self.ptc)
        self.assertIs(clone.CRE_UNITS, self.ptc.CRE_UNITS)

    def testUnknownNameStillRaises(self):
        with self.assertRaises(AttributeError):
            self.ptc.CRE_NOPE
        with self.assertRaises(AttributeError):
            self.ptc._cre_nope
