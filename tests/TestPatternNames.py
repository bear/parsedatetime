# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
The compiled patterns on Constants keep working under their public names, and
warn

parsedatetime reads its patterns under private names (_cre_date3). The public
CRE_* names, cre_source, cre_keys and re_option refer to the same objects but
are deprecated, and will be removed in 3.0 (issue #467).
"""

import copy
import re
import unittest
import warnings

import parsedatetime as pdt


class test(unittest.TestCase):
    def setUp(self):
        self.ptc = pdt.Constants("en_US", usePyICU=False)

    def read(self, name):
        """Read a deprecated attribute, checking that it warns once"""
        with self.assertWarns(DeprecationWarning) as caught:
            value = getattr(self.ptc, name)
        self.assertEqual(len(caught.warnings), 1, name)
        return value

    def testPublicNamesAreTheSamePatterns(self):
        for name in sorted(pdt._CRE_NAMES):
            with self.subTest(name):
                private = "_cre_" + name[4:].lower()
                self.assertIs(self.read(name), getattr(self.ptc, private))

    def testEveryPatternHasAPublicName(self):
        # added after the public names were deprecated, so it never had one
        private_only = {"CRE_LARGE_NUMBER"}
        self.assertEqual(set(pdt._CRE_NAMES), self.ptc._cre_keys - private_only)
        self.assertEqual(self.ptc._cre_keys, set(self.ptc._cre_source))
        self.assertEqual(self.read("cre_keys"), self.ptc._cre_keys)

    def testPatternsAreBuiltFromTheSourceAndOptions(self):
        self.assertIs(self.read("cre_source"), self.ptc._cre_source)
        self.assertEqual(self.read("re_option"), re.IGNORECASE | re.VERBOSE)
        compiled = re.compile(self.ptc._cre_source["CRE_DATE3"], self.ptc._re_option)
        self.assertEqual(self.read("CRE_DATE3").pattern, compiled.pattern)
        self.assertEqual(self.read("CRE_DATE3").flags, compiled.flags)

    def testAssigningAPatternReplacesTheOneInUse(self):
        cal = pdt.Calendar(self.ptc)
        self.assertGreater(cal.parse("next week")[1].accuracy, 0)
        with self.assertWarns(DeprecationWarning):
            self.ptc.CRE_MODIFIER = re.compile(r"(?!x)x")  # matches nothing
        self.assertIs(self.ptc._cre_modifier, self.read("CRE_MODIFIER"))
        self.assertEqual(cal.parse("next week")[1].accuracy, 0)

    def testChangingTheSourceBeforeFirstUseIsUsed(self):
        ptc = pdt.Constants("en_US", usePyICU=False)
        with self.assertWarns(DeprecationWarning):
            ptc.cre_source["CRE_DATE3"] = r"zzz"
        with self.assertWarns(DeprecationWarning):
            self.assertEqual(ptc.CRE_DATE3.pattern, "zzz")

    def testAssigningTheSourceOptionsAndKeysWarns(self):
        for name, value in (
            ("cre_source", dict(self.ptc._cre_source)),
            ("re_option", re.IGNORECASE),
            ("cre_keys", set(self.ptc._cre_keys)),
        ):
            with self.subTest(name):
                with self.assertWarns(DeprecationWarning):
                    setattr(self.ptc, name, value)
                self.assertIs(getattr(self.ptc, "_" + name), value)

    def testShallowCopyKeepsThePatterns(self):
        before = self.ptc._cre_units
        clone = copy.copy(self.ptc)
        self.assertIs(clone._cre_units, before)

    def testUnknownNameStillRaises(self):
        with self.assertRaises(AttributeError):
            self.ptc.CRE_NOPE
        with self.assertRaises(AttributeError):
            self.ptc._cre_nope

    def testEveryReadWarns(self):
        # the public name is never stored on the instance, so a second read of
        # the same pattern warns again
        for _ in range(3):
            self.read("CRE_UNITS")

    def testWarningNamesTheAttributeAndPointsAtTheCaller(self):
        with self.assertWarns(DeprecationWarning) as caught:
            self.ptc.CRE_DATE3
        self.assertEqual(caught.filename, __file__)
        message = str(caught.warning)
        self.assertIn("Constants.CRE_DATE3", message)
        self.assertIn("3.0", message)

    def testParsingWarnsAboutNothing(self):
        # warnings are errors for the whole suite, but make it explicit: no
        # parse(), nlp() or evalRanges() call may touch a deprecated name
        phrases = ("tomorrow at 5pm", "dec 25 - dec 31", "2 hours ago", "in 3 days")
        for locale in ("en_US", "de_DE", "fr_FR", "es", "ru_RU"):
            with self.subTest(locale):
                cal = pdt.Calendar(pdt.Constants(locale, usePyICU=False))
                with warnings.catch_warnings():
                    warnings.simplefilter("error")
                    for phrase in phrases:
                        cal.parse(phrase)
                        cal.nlp(phrase)
                        cal.evalRanges(phrase)
