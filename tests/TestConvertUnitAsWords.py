# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Tests the _convertUnitAsWords method.
"""
import sys
import unittest
import parsedatetime as pdt
from parsedatetime.context import pdtContext


class test(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar()
        self.tests = (('one', 1),
                      ('zero', 0),
                      ('eleven', 11),
                      ('forty two', 42),
                      ('a hundred', 100),
                      ('four hundred and fifteen', 415),
                      ('twelve thousand twenty', 12020),
                      ('nine hundred and ninety nine', 999),
                      ('three quintillion four billion', 3000000004000000000),
                      ('forty three thousand, nine hundred and ninety nine', 43999),
                      ('one hundred thirty three billion four hundred thousand three hundred fourteen', 133000400314),
                      ('an octillion', 1000000000000000000000000000)
                      )

    def testConversions(self):
        for pair in self.tests:
            self.assertEqual(self.cal._convertUnitAsWords(pair[0]), pair[1])


if __name__ == "__main__":
    unittest.main()
