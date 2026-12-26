# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test that modifier words do not make parse() time grow exponentially, and
that reusing nested parse results does not change results
"""

import threading
import time
import unittest
import warnings
from unittest import mock

import parsedatetime as pdt


class test(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar()
        self.start = time.struct_time((2026, 12, 22, 9, 30, 0, 1, 356, 0))

    def testRepeatedModifierIsFast(self):
        # used to double in time for every repetition (60 never finished)
        for text in (
            "x ago " * 60,
            "x next " * 60,
            "x from " * 60,
            "x before 3 " * 40,
            "next x last " * 40,
        ):
            began = time.time()
            self.cal.parse(text, self.start)
            self.assertLess(time.time() - began, 5, text[:20])

    def testNestedReuseDoesNotChangeResults(self):
        phrases = [
            "3 days ago",
            "x ago 3 days ago",
            "next friday",
            "2 weeks from next monday",
            "last week of x ago",
            "x ago x ago tomorrow",
            "in 5 minutes",
            "x before 3pm",
            "next month 10:30",
            "jan 5 ago",
            "a b c ago d from e",
        ]
        for text in phrases:
            fresh = pdt.Calendar().parse(text, self.start)
            reused = self.cal.parse(text, self.start)
            self.assertEqual(fresh, reused, text)
            # the same Calendar must give the same answer again
            self.assertEqual(fresh, self.cal.parse(text, self.start), text)

    def testFlagStyleStillWorks(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", pdt.pdt20DeprecationWarning)
            cal = pdt.Calendar(version=pdt.VERSION_FLAG_STYLE)
        self.assertEqual(cal.parse("x ago x ago tomorrow", self.start)[1], 1)
        self.assertEqual(cal.parse("x ago " * 30, self.start)[1], 0)

    def testContextStackUnwoundAfterError(self):
        with mock.patch.object(
            self.cal, "_partialParseModifier", side_effect=RuntimeError("boom")
        ):
            with self.assertRaises(RuntimeError):
                self.cal.parse("next friday", self.start)
        self.assertTrue(self.cal._ctxStack.isEmpty())
        # and the Calendar is still usable
        self.cal.parse("next friday", self.start)

    def testSharedCalendarAcrossThreads(self):
        phrases = [
            "x ago " * 25,
            "next friday",
            "3 days ago x ago",
            "x before 3pm",
            "tomorrow at noon",
        ]
        expected = {p: pdt.Calendar().parse(p, self.start) for p in phrases}
        errors = []

        def work():
            try:
                for _ in range(20):
                    for p in phrases:
                        if self.cal.parse(p, self.start) != expected[p]:
                            errors.append(p)
            except Exception as e:  # pragma: no cover
                errors.append(repr(e))

        threads = [threading.Thread(target=work) for _ in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
