# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test pdtContext
"""

import unittest

import parsedatetime as pdt
from parsedatetime.context import pdtContext

from . import utils


class test(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar(version=pdt.VERSION_CONTEXT_STYLE)
        self.start = utils.FIXED_NOW.timetuple()

    def testContext(self):
        self.assertEqual(
            self.cal.parse("5 min from now", self.start)[1],
            pdtContext(pdtContext.ACU_MIN | pdtContext.ACU_NOW),
        )
        self.assertEqual(
            self.cal.parse(
                "5 min from now", self.start, version=pdt.VERSION_FLAG_STYLE
            )[1],
            2,
        )
        self.assertEqual(
            self.cal.parse("7/11/2015", self.start)[1],
            pdtContext(pdtContext.ACU_YEAR | pdtContext.ACU_MONTH | pdtContext.ACU_DAY),
        )
        self.assertEqual(
            self.cal.parse("7/11/2015", self.start, version=pdt.VERSION_FLAG_STYLE)[1],
            1,
        )
        self.assertEqual(self.cal.parse("14/32/2015", self.start)[1], pdtContext(0))
        self.assertEqual(self.cal.parse("25:23", self.start)[1], pdtContext())

    def testEqualityWithOtherTypes(self):
        ctx = pdtContext(pdtContext.ACU_DAY)
        self.assertEqual(ctx, pdtContext(pdtContext.ACU_DAY))
        self.assertNotEqual(ctx, None)
        self.assertNotEqual(ctx, pdtContext.ACU_DAY)
        self.assertFalse(ctx == "day")

    def testSources(self):
        self.assertEqual(
            self.cal.parse("afternoon 5pm", self.start)[1],
            pdtContext(pdtContext.ACU_HALFDAY | pdtContext.ACU_HOUR),
        )

        self.assertEqual(
            self.cal.parse("morning", self.start)[1], pdtContext(pdtContext.ACU_HALFDAY)
        )

        self.assertEqual(self.cal.parse("night", self.start, version=1)[1], 2)

    def testThreadRun(self):
        from threading import Thread

        t = Thread(target=lambda: self.cal.evalRanges("4p-6p", self.start))
        # should not throw out AttributeError
        t.start()
        t.join()


if __name__ == "__main__":
    unittest.main()
