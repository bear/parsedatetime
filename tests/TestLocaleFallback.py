# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test the warning given when a requested locale is not available
"""

import unittest
import warnings

import pytest

import parsedatetime as pdt


class test(unittest.TestCase):
    def testUnavailableLocaleWarns(self):
        with pytest.warns(UserWarning, match="'it_IT'.*'en_US'") as record:
            ptc = pdt.Constants("it_IT", usePyICU=False)

        self.assertEqual(ptc.localeID, "en_US")
        # the warning points at the caller, not at parsedatetime
        self.assertEqual(record[0].filename, __file__)

    def testWarningNamesTheChosenFallback(self):
        with pytest.warns(UserWarning, match="'it_IT'.*'en_AU'"):
            ptc = pdt.Constants("it_IT", usePyICU=False, fallbackLocales=["en_AU"])

        self.assertEqual(ptc.localeID, "en_AU")

    def testFallbackSequenceIsCopiedBeforeAddingEnglish(self):
        for locales in (["en_AU"], ("en_AU",)):
            with self.subTest(locales=locales):
                ptc = pdt.Constants(usePyICU=False, fallbackLocales=locales)
                self.assertEqual(ptc.fallbackLocales, ["en_AU", "en_US"])
                self.assertEqual(list(locales), ["en_AU"])

    def testNoWarningForAvailableOrDefaultLocale(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            for localeID in (None, "en_US", "en_GB", "fr_FR"):
                pdt.Constants(localeID, usePyICU=False)


if __name__ == "__main__":
    unittest.main()
