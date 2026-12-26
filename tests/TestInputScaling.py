# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Guard how parse()/nlp() cost grows with input length (issue #466)

Each case times the same kind of text at two sizes, one four times the other.
Linear growth gives a ratio near 4 and quadratic growth gives one near 16, so a
ratio above RATIO_LIMIT means the cost is worse than linear. Comparing two
timings from the same run is much less sensitive to a slow or busy machine than
an absolute limit, and each size is timed twice, keeping the faster run.

These inputs are quadratic today, so each test is marked as an expected
failure. When the cost is fixed the test reports an unexpected success: remove
the marker from that test.
"""

import time
import unittest

import parsedatetime as pdt

from . import utils

RATIO_LIMIT = 8
ROUNDS = 2


class test(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar()
        self.start = utils.FIXED_NOW.timetuple()

    def _best(self, method, text):
        best = None
        for _ in range(ROUNDS):
            began = time.perf_counter()
            method(text, self.start)
            took = time.perf_counter() - began
            best = took if best is None else min(best, took)
        return best

    def assertScalesLinearly(self, method, make, small):
        large = small * 4
        method(make(10), self.start)  # warm up: compile the patterns first
        fast = self._best(method, make(small))
        slow = self._best(method, make(large))
        # a floor keeps timer noise on very fast runs from inflating the ratio
        ratio = slow / max(fast, 0.005)
        self.assertLess(
            ratio,
            RATIO_LIMIT,
            "%s took %.3fs at %d chars and %.3fs at %d chars (ratio %.1f)"
            % (method.__name__, fast, small, slow, large, ratio),
        )

    @unittest.expectedFailure
    def testNlpWhitespaceRun(self):
        self.assertScalesLinearly(self.cal.nlp, lambda n: "a" + " " * n + "b", 250)

    @unittest.expectedFailure
    def testNlpWhitespaceRunBeforeMonth(self):
        self.assertScalesLinearly(self.cal.nlp, lambda n: "a" + " " * n + "b june", 250)

    @unittest.expectedFailure
    def testParseWhitespaceRun(self):
        self.assertScalesLinearly(self.cal.parse, lambda n: "a" + " " * n + "b", 200)

    @unittest.expectedFailure
    def testParseRepeatedModifier(self):
        self.assertScalesLinearly(self.cal.parse, lambda n: "next " * (n // 5), 200)

    @unittest.expectedFailure
    def testNlpRepeatedModifier(self):
        self.assertScalesLinearly(self.cal.nlp, lambda n: "next " * (n // 5), 250)

    @unittest.expectedFailure
    def testNlpRepeatedDurations(self):
        self.assertScalesLinearly(
            self.cal.nlp, lambda n: "3 days and " * (n // 11), 550
        )

    @unittest.expectedFailure
    def testNlpRepeatedDates(self):
        self.assertScalesLinearly(
            self.cal.nlp, lambda n: "tomorrow and " * (n // 13), 520
        )

    @unittest.expectedFailure
    def testParseRepeatedDots(self):
        self.assertScalesLinearly(
            self.cal.parse, lambda n: "1.1.1.1.1.1.1.1.1.1 " * (n // 20), 200
        )
