# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test explicitly signed quantities before "ago"
"""

import datetime
import unittest

import parsedatetime as pdt


class test(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar()
        self.source = datetime.datetime(2026, 12, 30, 12, 0)

    def parse(self, text):
        return self.cal.parseDT(text, sourceTime=self.source)[0]

    def testNegativeQuantityAgoCountsForward(self):
        self.assertEqual(
            self.parse("-5 days ago"), datetime.datetime(2027, 1, 4, 12, 0)
        )
        self.assertEqual(
            self.parse("-1 hour ago"), datetime.datetime(2026, 12, 30, 13, 0)
        )

    def testSignedQuantityKeepsExistingReadings(self):
        self.assertEqual(
            self.parse("+5 days ago"), datetime.datetime(2026, 12, 25, 12, 0)
        )
        self.assertEqual(
            self.parse("-5 days"), datetime.datetime(2026, 12, 25, 12, 0)
        )
        self.assertEqual(
            self.parse("in -5 days"), datetime.datetime(2026, 12, 25, 12, 0)
        )
        self.assertEqual(
            self.parse("5 days ago"), datetime.datetime(2026, 12, 25, 12, 0)
        )
