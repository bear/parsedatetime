# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Guard how parse()/nlp() cost grows with input length (issue #466)

Each case times the same kind of text at two sizes, one four times the other.
Linear growth gives a ratio near 4 and quadratic growth gives one near 16, so a
ratio above RATIO_LIMIT means the cost is worse than linear. Comparing two
timings from the same run is much less sensitive to a slow or busy machine than
an absolute limit. The faster of several runs is kept: the small size is cheap
and its timing decides the ratio, so it gets more runs than the large one.

These inputs are quadratic today, so each test is marked as an expected
failure. When the cost is fixed the test reports an unexpected success: remove
the marker from that test.
"""

import time
import unittest

import parsedatetime as pdt

from . import utils

RATIO_LIMIT = 8
SMALL_ROUNDS = 5
LARGE_ROUNDS = 2
# only keeps the ratio finite: a larger floor hides quadratic growth on a fast
# machine, where the small size takes just a few milliseconds
MIN_SECONDS = 0.0005


class test(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar()
        self.start = utils.FIXED_NOW.timetuple()

    def _best(self, method, text, rounds):
        best = None
        for _ in range(rounds):
            began = time.perf_counter()
            method(text, self.start)
            took = time.perf_counter() - began
            best = took if best is None else min(best, took)
        return best

    def assertScalesLinearly(self, method, make, small):
        large = small * 4
        method(make(10), self.start)  # warm up: compile the patterns first
        fast = self._best(method, make(small), SMALL_ROUNDS)
        slow = self._best(method, make(large), LARGE_ROUNDS)
        ratio = slow / max(fast, MIN_SECONDS)
        self.assertLess(
            ratio,
            RATIO_LIMIT,
            "%s took %.3fs at %d chars and %.3fs at %d chars (ratio %.1f)"
            % (method.__name__, fast, small, slow, large, ratio),
        )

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

    def testWhitespaceRunAtTheLimitIsFast(self):
        # CRE_DATE3 is skipped without a month name (#466). Before that, a
        # whitespace run at the limit took 14 s in nlp() and 0.5 s in parse();
        # now it takes about 0.2 s and 0.01 s. What is left grows faster than
        # linearly, but too little for a ratio to tell reliably.
        for meth, limit, seconds in (
            (self.cal.nlp, self.cal.max_nlp_length, 2),
            (self.cal.parse, self.cal.max_parse_length, 0.2),
        ):
            text = "a" + " " * (limit - 2) + "b"
            began = time.perf_counter()
            meth(text, self.start)
            took = time.perf_counter() - began
            self.assertLess(took, seconds, "%s took %.3fs" % (meth.__name__, took))

    def testWhitespaceRunBeforeMonthAtTheLimitIsFast(self):
        # CRE_DATE3 used to be tried from every space of a whitespace run (#466),
        # so nlp() took 20 s on a run of spaces at the limit followed by a month
        # name. Now it takes about 0.4 s. CRE_QUNITS still grows faster than linearly
        # on such a run, so a ratio test (250 and 1,000 characters, ratio about 9
        # against a limit of 8) is too close to the limit to give a stable
        # result: it passed on a fast CI runner, which an expected failure reports
        # as a failure. The ratio test comes back when CRE_QUNITS is fixed.
        for meth, limit, seconds in (
            (self.cal.nlp, self.cal.max_nlp_length, 3),
            (self.cal.parse, self.cal.max_parse_length, 0.3),
        ):
            text = "a" + " " * (limit - 8) + "b june"
            began = time.perf_counter()
            meth(text, self.start)
            took = time.perf_counter() - began
            self.assertLess(took, seconds, "%s took %.3fs" % (meth.__name__, took))
